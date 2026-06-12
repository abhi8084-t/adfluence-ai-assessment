"""
challenge_2/services/optimizer_service.py
Orchestrates the campaign optimization pipeline.
"""
from app.challenge_2.core.cohort_generator import find_best_cohort
from app.challenge_2.models.optimizer_models import CohortResult, Creator, OptimizeRequest
from app.challenge_2.services.creator_repository import load_default_creators
from app.common.logger import get_logger

logger = get_logger(__name__)


class OptimizerService:
    """Single Responsibility: orchestrates core modules for campaign optimization."""

    def optimize(self, request: OptimizeRequest) -> CohortResult:
        creators: list[Creator] = request.creators or load_default_creators()

        logger.info(
            "Optimization started - creators=%d budget=%.2f",
            len(creators),
            request.max_budget,
        )

        best_cohort, cost, score = find_best_cohort(
            creators=creators,
            target_topics=request.target_topics,
            max_budget=request.max_budget,
        )

        if not best_cohort:
            logger.warning("No valid cohort found within budget=%.2f", request.max_budget)
            return CohortResult(
                selected_creator_ids=[],
                total_actual_cost=0.0,
                optimized_synergy_score=0.0,
            )

        result = CohortResult(
            selected_creator_ids=[c.id for c in best_cohort],
            total_actual_cost=cost,
            optimized_synergy_score=round(score, 2),
        )
        logger.info(
            "Best cohort: %s | cost=%.2f | score=%.2f",
            result.selected_creator_ids,
            cost,
            score,
        )
        return result
