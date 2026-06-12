"""
challenge_1/routes/compliance_routes.py
FastAPI router for compliance scanning endpoints.
"""
from fastapi import APIRouter, HTTPException, status
from app.challenge_1.models.compliance_models import ComplianceRequest, ComplianceResult
from app.challenge_1.services.compliance_service import ComplianceService
from app.challenge_1.services.llm_service import GroqLLMService
from app.challenge_1.clients.webhook_client import WebhookClient
from app.common.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/compliance", tags=["Compliance"])

# Dependency wiring (simple manual DI — no framework needed at this scale)
def _get_service() -> ComplianceService:
    return ComplianceService(
        llm_service=GroqLLMService(),
        webhook_client=WebhookClient(),
    )


@router.post(
    "/scan",
    response_model=ComplianceResult,
    status_code=status.HTTP_200_OK,
    summary="Scan influencer transcript for compliance violations",
)
def scan_compliance(request: ComplianceRequest) -> ComplianceResult:
    """
    Accepts a transcript and brand rules.
    Returns keyword violations + semantic LLM analysis + webhook status.
    """
    try:
        service = _get_service()
        return service.run(request)
    except ValueError as exc:
        logger.warning("Validation error: %s", exc)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except Exception as exc:
        logger.error("Unexpected error in compliance scan: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/health", tags=["Health"])
def health() -> dict:
    return {"status": "ok", "service": "compliance"}