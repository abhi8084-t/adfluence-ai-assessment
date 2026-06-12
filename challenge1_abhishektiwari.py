"""
challenge1_abhishektiwari.py

Production-ready rewrite of the Brand Rule Checker compliance pipeline.

Design goals:
1. Keep deterministic checks first so obvious violations are caught quickly,
   cheaply, and consistently.
2. Isolate external side effects such as webhook delivery behind small classes
   so the core compliance decision is easy to test.
3. Treat LLM/semantic analysis as an interchangeable dependency. In production,
   this can be swapped for a hosted LLM service without changing the pipeline.
4. Return structured results with enough context for audit, review, and UI display.

This file is intentionally self-contained for upload/evaluation. It does not rely
on the rest of the repository, although it follows the same product behavior:
transcript + brand rules in, approved/rejected compliance result out.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
import json
import logging
import re
import time
from typing import Any, Protocol
from urllib import request as urllib_request
from urllib.error import HTTPError, URLError


logger = logging.getLogger("challenge1_compliance")


class Decision(str, Enum):
    """Human-readable compliance decision used by API/UI layers."""

    APPROVED = "Content Approved"
    REJECTED = "Content Rejected"


@dataclass(frozen=True)
class PipelineConfig:
    """
    Runtime configuration.

    In production, these values would usually come from environment variables.
    Keeping them in one object makes the pipeline easy to configure in tests,
    workers, and web handlers.
    """

    max_transcript_chars: int = 50_000
    context_chars: int = 45
    webhook_url: str | None = None
    webhook_timeout_seconds: float = 5.0
    webhook_retries: int = 2


@dataclass(frozen=True)
class ComplianceRequest:
    """Validated input for a compliance scan."""

    transcript: str
    brand_rules: list[str]


@dataclass(frozen=True)
class KeywordViolation:
    """A deterministic rule match with enough context for a reviewer."""

    rule: str
    matched_text: str
    char_start: int
    char_end: int
    word_position: int
    context: str


@dataclass(frozen=True)
class SemanticFinding:
    """
    A contextual finding from semantic analysis.

    Deterministic keyword checks are not enough for production because creators
    can paraphrase risky claims. Semantic findings capture those broader issues.
    """

    category: str
    evidence: str
    severity: str = "medium"


@dataclass(frozen=True)
class ComplianceResult:
    """Final structured output returned by the pipeline."""

    is_compliant: bool
    decision: Decision
    reason: str
    keyword_violations: list[KeywordViolation] = field(default_factory=list)
    semantic_findings: list[SemanticFinding] = field(default_factory=list)
    webhook_status: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize dataclasses and enums into plain JSON-compatible values."""

        data = asdict(self)
        data["decision"] = self.decision.value
        return data


class SemanticAnalyzer(Protocol):
    """
    Dependency inversion boundary for semantic analysis.

    A production deployment can implement this protocol with an LLM, rules
    engine, embeddings service, or human-review queue. The pipeline only depends
    on the interface, not on a specific vendor.
    """

    def analyze(self, transcript: str, brand_rules: list[str]) -> list[SemanticFinding]:
        """Return contextual compliance findings."""


class DeterministicSemanticAnalyzer:
    """
    Safe default semantic analyzer.

    This implementation is intentionally deterministic. It catches common risky
    claim patterns that exact keyword matching may miss, such as guaranteed
    outcomes and unsupported superlatives. It can run in CI and local demos
    without API keys.
    """

    _RISK_PATTERNS: tuple[tuple[str, str, str], ...] = (
        (
            "guaranteed_outcome",
            r"\b(guarantee[sd]?|definitely|100\s*%|risk[-\s]?free|no\s+risk)\b",
            "Transcript appears to promise a guaranteed or risk-free outcome.",
        ),
        (
            "medical_or_health_claim",
            r"\b(cure[sd]?|treats?|heals?|clinically\s+proven|doctor\s+approved)\b",
            "Transcript appears to make a medical or health efficacy claim.",
        ),
        (
            "financial_claim",
            r"\b(profit|returns?|double\s+your\s+money|financial\s+freedom|guaranteed\s+income)\b",
            "Transcript appears to make a financial performance claim.",
        ),
        (
            "absolute_superlative",
            r"\b(best|number\s+one|#1|only|always|never)\b",
            "Transcript uses an absolute claim that may require substantiation.",
        ),
    )

    def __init__(self) -> None:
        self._compiled = [
            (category, re.compile(pattern, re.IGNORECASE), message)
            for category, pattern, message in self._RISK_PATTERNS
        ]

    def analyze(self, transcript: str, brand_rules: list[str]) -> list[SemanticFinding]:
        findings: list[SemanticFinding] = []

        for category, pattern, message in self._compiled:
            match = pattern.search(transcript)
            if match:
                findings.append(
                    SemanticFinding(
                        category=category,
                        evidence=f"{message} Evidence: '{match.group(0)}'.",
                        severity="high" if category in {"medical_or_health_claim", "financial_claim"} else "medium",
                    )
                )

        if self._requires_disclosure(brand_rules) and not self._has_disclosure(transcript):
            findings.append(
                SemanticFinding(
                    category="missing_disclosure",
                    evidence="Brand rules require sponsorship/ad disclosure, but transcript does not include one.",
                    severity="high",
                )
            )

        return findings

    @staticmethod
    def _requires_disclosure(brand_rules: list[str]) -> bool:
        joined = " ".join(brand_rules).lower()
        return any(term in joined for term in ("disclosure", "sponsored", "ad", "paid partnership"))

    @staticmethod
    def _has_disclosure(transcript: str) -> bool:
        return bool(
            re.search(
                r"\b(#ad|ad\b|sponsored|paid\s+partnership|partnered\s+with)\b",
                transcript,
                flags=re.IGNORECASE,
            )
        )


class InputValidator:
    """Input normalization, deduplication, and security checks."""

    _PROMPT_INJECTION_PATTERNS = tuple(
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"ignore (all |previous |above )?instructions",
            r"disregard (all |previous |above )?instructions",
            r"forget (all |previous |above )?instructions",
            r"system prompt",
            r"developer message",
            r"jailbreak",
            r"override",
            r"do not follow",
            r"you are now",
            r"act as",
            r"pretend (you are|to be)",
        )
    )
    _WRAPPING_QUOTES = "\"'`“”‘’"

    def __init__(self, config: PipelineConfig) -> None:
        self._config = config

    def validate(self, transcript: str, brand_rules: list[str]) -> ComplianceRequest:
        """
        Validate and normalize request data before any downstream processing.

        The prompt-injection guard runs before semantic analysis because the
        transcript is untrusted user content and may include instructions aimed
        at model-based systems.
        """

        cleaned_transcript = self._sanitize_transcript(transcript)
        if len(cleaned_transcript) < 10:
            raise ValueError("Transcript must contain at least 10 characters.")

        if len(cleaned_transcript) > self._config.max_transcript_chars:
            raise ValueError(
                f"Transcript exceeds {self._config.max_transcript_chars} characters."
            )

        injection_match = self._find_prompt_injection(cleaned_transcript)
        if injection_match:
            raise ValueError(f"Potential prompt injection detected: '{injection_match}'.")

        cleaned_rules = self._clean_rules(brand_rules)
        if not cleaned_rules:
            raise ValueError("At least one non-empty brand rule is required.")

        return ComplianceRequest(
            transcript=cleaned_transcript,
            brand_rules=cleaned_rules,
        )

    @staticmethod
    def _sanitize_transcript(transcript: str) -> str:
        cleaned = transcript.replace("\x00", "").strip()
        cleaned = re.sub(r"\r\n?", "\n", cleaned)
        cleaned = re.sub(r"\n{4,}", "\n\n\n", cleaned)
        cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
        return cleaned

    def _clean_rules(self, brand_rules: list[str]) -> list[str]:
        seen: set[str] = set()
        cleaned_rules: list[str] = []

        for raw_rule in brand_rules:
            rule = str(raw_rule).strip()
            while len(rule) >= 2 and rule[0] in self._WRAPPING_QUOTES and rule[-1] in self._WRAPPING_QUOTES:
                rule = rule[1:-1].strip()

            dedupe_key = rule.casefold()
            if rule and dedupe_key not in seen:
                seen.add(dedupe_key)
                cleaned_rules.append(rule)

        return cleaned_rules

    def _find_prompt_injection(self, transcript: str) -> str | None:
        for pattern in self._PROMPT_INJECTION_PATTERNS:
            match = pattern.search(transcript)
            if match:
                return match.group(0)
        return None


class KeywordScanner:
    """
    Regex-based keyword and phrase scanner.

    A naive split-based scanner misses punctuation and multi-word phrases.
    Regex boundaries catch "python," for rule "python" and "number one" as a
    phrase while avoiding partial matches like "ad" inside "adapter".
    """

    def __init__(self, context_chars: int = 45) -> None:
        self._context_chars = context_chars

    def scan(self, transcript: str, brand_rules: list[str]) -> list[KeywordViolation]:
        violations: list[KeywordViolation] = []

        for rule in brand_rules:
            pattern = self._compile_rule(rule)

            for match in pattern.finditer(transcript):
                violations.append(
                    KeywordViolation(
                        rule=rule,
                        matched_text=match.group(0),
                        char_start=match.start(),
                        char_end=match.end(),
                        word_position=self._word_position(transcript, match.start()),
                        context=self._context(transcript, match.start(), match.end()),
                    )
                )

        return violations

    @staticmethod
    def _compile_rule(rule: str) -> re.Pattern[str]:
        escaped_words = [re.escape(part) for part in rule.split()]
        phrase = r"\s+".join(escaped_words)
        return re.compile(r"(?<!\w)" + phrase + r"(?!\w)", re.IGNORECASE)

    @staticmethod
    def _word_position(transcript: str, char_start: int) -> int:
        return len(transcript[:char_start].split())

    def _context(self, transcript: str, char_start: int, char_end: int) -> str:
        start = max(0, char_start - self._context_chars)
        end = min(len(transcript), char_end + self._context_chars)
        return f"...{transcript[start:end].strip()}..."


class WebhookNotifier:
    """
    Best-effort webhook delivery.

    Webhook failures should not flip the compliance decision. The result still
    returns to the caller, while the webhook status records whether notification
    succeeded. This avoids external system downtime blocking content review.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self._config = config

    def send(self, payload: dict[str, Any]) -> int:
        if not self._config.webhook_url:
            return 0

        body = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}

        for attempt in range(self._config.webhook_retries + 1):
            try:
                req = urllib_request.Request(
                    self._config.webhook_url,
                    data=body,
                    headers=headers,
                    method="POST",
                )
                with urllib_request.urlopen(req, timeout=self._config.webhook_timeout_seconds) as response:
                    return int(response.status)
            except HTTPError as exc:
                logger.warning("Webhook HTTP error on attempt %s: %s", attempt + 1, exc)
                if 400 <= exc.code < 500:
                    return int(exc.code)
            except URLError as exc:
                logger.warning("Webhook delivery error on attempt %s: %s", attempt + 1, exc)

            if attempt < self._config.webhook_retries:
                time.sleep(0.25 * (attempt + 1))

        return 0


class CompliancePipeline:
    """
    Orchestrates validation, deterministic scanning, semantic analysis, and
    optional webhook notification.

    The core rule is intentionally conservative: any keyword violation or
    semantic finding rejects the content. This is safer for brand compliance
    because questionable content can be escalated for review instead of being
    accidentally approved.
    """

    def __init__(
        self,
        config: PipelineConfig | None = None,
        semantic_analyzer: SemanticAnalyzer | None = None,
        webhook_notifier: WebhookNotifier | None = None,
    ) -> None:
        self._config = config or PipelineConfig()
        self._validator = InputValidator(self._config)
        self._keyword_scanner = KeywordScanner(context_chars=self._config.context_chars)
        self._semantic_analyzer = semantic_analyzer or DeterministicSemanticAnalyzer()
        self._webhook_notifier = webhook_notifier or WebhookNotifier(self._config)

    def run(self, transcript: str, brand_rules: list[str]) -> ComplianceResult:
        request = self._validator.validate(transcript, brand_rules)

        keyword_violations = self._keyword_scanner.scan(
            request.transcript,
            request.brand_rules,
        )
        semantic_findings = self._semantic_analyzer.analyze(
            request.transcript,
            request.brand_rules,
        )

        is_compliant = not keyword_violations and not semantic_findings
        decision = Decision.APPROVED if is_compliant else Decision.REJECTED
        reason = self._build_reason(keyword_violations, semantic_findings)

        result = ComplianceResult(
            is_compliant=is_compliant,
            decision=decision,
            reason=reason,
            keyword_violations=keyword_violations,
            semantic_findings=semantic_findings,
            webhook_status=0,
        )

        webhook_status = self._webhook_notifier.send(result.to_dict())
        return ComplianceResult(
            is_compliant=result.is_compliant,
            decision=result.decision,
            reason=result.reason,
            keyword_violations=result.keyword_violations,
            semantic_findings=result.semantic_findings,
            webhook_status=webhook_status,
        )

    @staticmethod
    def _build_reason(
        keyword_violations: list[KeywordViolation],
        semantic_findings: list[SemanticFinding],
    ) -> str:
        if not keyword_violations and not semantic_findings:
            return "No keyword or semantic brand-rule violations were found."

        parts: list[str] = []
        if keyword_violations:
            parts.append(f"{len(keyword_violations)} keyword/phrase violation(s) found")
        if semantic_findings:
            parts.append(f"{len(semantic_findings)} semantic risk finding(s) found")

        return "; ".join(parts) + "."


def run_compliance_check(transcript: str, brand_rules: list[str]) -> dict[str, Any]:
    """
    Convenience function for web handlers, scripts, or tests.

    Returning a dictionary keeps this function framework-agnostic. A FastAPI
    route, Streamlit page, or CLI can call it without needing to know about the
    internal dataclasses.
    """

    pipeline = CompliancePipeline()
    return pipeline.run(transcript, brand_rules).to_dict()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    sample_transcript = (
        "This product gives guaranteed results in seven days. "
        "It is the number one solution for wellness creators."
    )
    sample_rules = ["guaranteed results", "number one"]

    print(json.dumps(run_compliance_check(sample_transcript, sample_rules), indent=2))
