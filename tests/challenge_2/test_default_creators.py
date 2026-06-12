"""
Tests for backend-owned default creator data.
"""
from app.challenge_2.models.optimizer_models import OptimizeRequest
from app.challenge_2.services.optimizer_service import OptimizerService


def test_optimizer_uses_backend_default_creators_when_request_omits_creators():
    request = OptimizeRequest(
        target_topics=["tech", "hardware", "fitness", "wellness", "lifestyle"],
        max_budget=14000,
    )

    result = OptimizerService().optimize(request)

    assert result.selected_creator_ids
    assert "CR-04" not in result.selected_creator_ids or "CR-01" not in result.selected_creator_ids
    assert result.total_actual_cost <= 14000


def test_high_budget_selects_best_non_conflicting_default_cohort():
    request = OptimizeRequest(
        target_topics=["tech", "hardware", "fitness", "wellness", "lifestyle"],
        max_budget=123445555,
    )

    result = OptimizerService().optimize(request)

    assert result.selected_creator_ids == ["CR-01", "CR-02", "CR-05", "CR-06"]
    assert result.total_actual_cost == 18000.0
    assert result.optimized_synergy_score == 775357.14
