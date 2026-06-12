"""
challenge_1/services/compliance_service.py

Orchestrator — ties together keyword scanner, LLM service, and webhook client.
Depends on BaseLLMService abstraction (SOLID-D), not on GroqLLMService directly.

Flow:
  1. Validate + sanitize inputs
  2. Keyword scan (fast, regex)
  3. LLM semantic analysis (deep, contextual)
  4. Build result
  5. Fire webhook (non-blocking on failure)
"""
from app.challenge_1.models.compliance_models import (
    ComplianceRequest,
    ComplianceResult,
    SemanticResult,
)
from app.challenge_1.services.keyword_scanner import scan_keywords
from app.challenge_1.clients.webhook_client import WebhookClient
from app.challenge_1.utils.validators import (
    check_prompt_injection,
    sanitize_transcript,
    validate_brand_rules,
)
from app.common.base_llm import BaseLLMService
from app.common.logger import get_logger

logger = get_logger(__name__)


class ComplianceService:
    """
    SOLID-D: depends on BaseLLMService, not on ChatGroq.
    Inject any LLM implementation at construction time.
    """

    def __init__(self, llm_service: BaseLLMService, webhook_client: WebhookClient) -> None:
        self._llm = llm_service
        self._webhook = webhook_client

    def run(self, request: ComplianceRequest) -> ComplianceResult:
        logger.info("Starting compliance scan — transcript_len=%d", len(request.transcript))

        # ── Step 1: Security — prompt injection guard ───────────────────
        is_safe, reason = check_prompt_injection(request.transcript)
        if not is_safe:
            logger.warning("Prompt injection blocked: %s", reason)
            return ComplianceResult(
                is_compliant=False,
                keyword_violations=[],
                semantic_result=SemanticResult(
                    is_compliant=False,
                    reason=f"Request blocked — {reason}",
                    violations=[reason],
                ),
                webhook_status=0,
            )

        # ── Step 2: Sanitize inputs ─────────────────────────────────────
        transcript = sanitize_transcript(request.transcript)
        rules = validate_brand_rules(request.brand_rules)

        # ── Step 3: Keyword scan ────────────────────────────────────────
        keyword_violations = scan_keywords(transcript, rules)

        # ── Step 4: LLM semantic analysis ──────────────────────────────
        try:
            llm_output = self._llm.analyze_compliance(transcript, rules)
            semantic = SemanticResult(
                is_compliant=llm_output.get("is_compliant", False),
                reason=llm_output.get("reason", ""),
                violations=llm_output.get("violations", []),
            )
        except Exception as exc:
            logger.error("LLM analysis failed: %s", exc)
            semantic = SemanticResult(
                is_compliant=False,
                reason=f"LLM analysis unavailable: {exc}",
                violations=[],
            )

        overall_compliant = semantic.is_compliant and len(keyword_violations) == 0

        # ── Step 5: Webhook delivery ────────────────────────────────────
        webhook_status = self._webhook.send({
            "semantic_result": semantic.model_dump(),
            "keyword_violations": [v.model_dump() for v in keyword_violations],
            "is_compliant": overall_compliant,
        })

        logger.info("Compliance scan complete — compliant=%s", overall_compliant)

        return ComplianceResult(
            is_compliant=overall_compliant,
            keyword_violations=keyword_violations,
            semantic_result=semantic,
            webhook_status=webhook_status,
        )