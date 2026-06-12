from fastapi import APIRouter

from app.challenge_2.models.optimizer_models import CohortResult, OptimizeRequest
from app.challenge_2.services.optimizer_service import OptimizerService


router = APIRouter(prefix="/optimizer", tags=["optimizer"])
service = OptimizerService()


@router.post("/run", response_model=CohortResult)
def run_optimizer(request: OptimizeRequest) -> CohortResult:
    return service.optimize(request)
