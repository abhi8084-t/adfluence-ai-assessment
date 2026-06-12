"""
challenge_2/core/budget_calculator.py
Single Responsibility: ONLY cost and budget calculations.

Group discount rule (per spec):
  len(cohort) > 2  →  effective_cost = 0.90 * sum(costs)
  otherwise        →  effective_cost = sum(costs)

Discount applies ONLY to cost/budget check, NOT to synergy score.
"""
from app.challenge_2.models.optimizer_models import Creator

GROUP_DISCOUNT_THRESHOLD = 2
GROUP_DISCOUNT_RATE = 0.90


def effective_cost(cohort: list[Creator]) -> float:
    """Calculate actual cost after group discount if applicable."""
    total = sum(c.cost for c in cohort)
    if len(cohort) > GROUP_DISCOUNT_THRESHOLD:
        return round(GROUP_DISCOUNT_RATE * total, 2)
    return round(total, 2)


def is_within_budget(cohort: list[Creator], max_budget: float) -> bool:
    """Return True if effective cost is within budget."""
    return effective_cost(cohort) <= max_budget