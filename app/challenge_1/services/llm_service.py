"""
challenge_1/services/llm_service.py

LangChain LCEL pipeline with Groq backend.
Implements BaseLLMService (SOLID — Open/Closed + Dependency Inversion).

Pipeline: ChatPromptTemplate | ChatGroq.with_retry() | JsonOutputParser
Structured output via Pydantic — no raw json.loads() anywhere.

Flaws fixed from prototype:
  - raw json.loads(llm_output)  → JsonOutputParser with Pydantic schema
  - no retries                  → .with_retry() on the chain
  - no timeout                  → timeout set on ChatGroq
  - prompt injection possible   → transcript wrapped in XML delimiters
  - hardcoded model             → loaded from settings
"""
from typing import Any
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.exceptions import OutputParserException
from pydantic import BaseModel, Field
from app.common.base_llm import BaseLLMService
from app.common.logger import get_logger
from app.config import get_settings

logger = get_logger(__name__)
settings = get_settings()


# ── Pydantic schema for LLM structured output ──────────────────────────
class _LLMComplianceOutput(BaseModel):
    is_compliant: bool = Field(description="True if transcript is compliant")
    reason: str = Field(description="Explanation of the compliance decision")
    violations: list[str] = Field(
        default_factory=list,
        description="List of specific violations found",
    )


# ── Prompt template — transcript in XML tags to prevent injection ───────
_SYSTEM = (
    "You are a brand compliance analyst. "
    "Analyze the influencer transcript strictly against the provided brand rules. "
    "Respond ONLY with a valid JSON object matching the schema provided. "
    "Do not add markdown, backticks, or extra commentary."
)

_HUMAN = """
Brand Rules:
{brand_rules}

Transcript to analyze:
<transcript>
{transcript}
</transcript>

Return JSON with keys: is_compliant (bool), reason (str), violations (list[str]).
"""

_PROMPT = ChatPromptTemplate.from_messages([
    ("system", _SYSTEM),
    ("human", _HUMAN),
])


# ── Concrete LLM service — SOLID: Open for extension, closed for modification
class GroqLLMService(BaseLLMService):
    """
    LangChain + Groq implementation of BaseLLMService.
    To switch to OpenAI: create OpenAILLMService(BaseLLMService) — no other code changes.
    """

    def __init__(self) -> None:
        self._llm = ChatGroq(
            model=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            request_timeout=30,
            groq_api_key=settings.GROQ_API_KEY,
        )
        self._fallback_llm = ChatGroq(
            model=settings.LLM_FALLBACK_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            request_timeout=30,
            groq_api_key=settings.GROQ_API_KEY,
        )
        self._parser = JsonOutputParser(pydantic_object=_LLMComplianceOutput)
        self._chain = (
            _PROMPT
            | self._llm.with_retry(stop_after_attempt=settings.LLM_MAX_RETRIES)
            | self._parser
        )
        self._fallback_chain = _PROMPT | self._fallback_llm | self._parser

    def analyze_compliance(
        self,
        transcript: str,
        brand_rules: list[str],
    ) -> dict[str, Any]:
        """
        Run semantic compliance analysis. Falls back to smaller model on failure.
        """
        rules_str = "\n".join(f"- {r}" for r in brand_rules)
        payload = {"transcript": transcript, "brand_rules": rules_str}

        try:
            logger.info("Running LLM compliance analysis with model: %s", settings.LLM_MODEL)
            result = self._chain.invoke(payload)
            logger.info("LLM analysis complete — is_compliant=%s", result.get("is_compliant"))
            return result

        except OutputParserException as exc:
            logger.error("Parser error on primary model, trying fallback: %s", exc)
            result = self._fallback_chain.invoke(payload)
            return result

        except Exception as exc:
            logger.error("LLM call failed entirely: %s", exc)
            raise