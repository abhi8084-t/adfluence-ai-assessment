
from pydantic import BaseModel, Field, field_validator


class ComplianceRequest(BaseModel):
    transcript: str = Field(..., min_length=10, max_length=50_000, description="Influencer video transcript text")
    brand_rules: list[str] = Field(..., min_length=1, description="List of brand compliance rules")

    @field_validator("transcript")
    @classmethod
    def no_empty_transcript(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Transcript must not be empty or whitespace.")
        return v.strip()

    @field_validator("brand_rules")
    @classmethod
    def rules_not_empty(cls, v: list[str]) -> list[str]:
        cleaned = [r.strip() for r in v if r.strip()]
        if not cleaned:
            raise ValueError("At least one non-empty brand rule is required.")
        return cleaned


class KeywordViolation(BaseModel):
    rule: str
    matched_token: str
    position: int
    context: str = Field(default="", description="Surrounding words for context")


class SemanticResult(BaseModel):
    is_compliant: bool
    reason: str
    violations: list[str] = Field(default_factory=list)


class ComplianceResult(BaseModel):
    is_compliant: bool
    keyword_violations: list[KeywordViolation] = Field(default_factory=list)
    semantic_result: SemanticResult
    webhook_status: int = Field(default=0, description="HTTP status from webhook call")