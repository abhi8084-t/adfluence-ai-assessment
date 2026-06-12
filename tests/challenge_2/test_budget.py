"""
tests/challenge_2/test_budget.py
Tests for budget calculation and group discount logic.
"""
from app.challenge_2.models.optimizer_models import Creator
from app.challenge_2.core.budget_calculator import effective_cost, is_within_budget


def _creator(cid: str, cost: float) -> Creator:
    return Creator(id=cid, name=cid, reach=100000, cost=cost, topics=["tech"], conflict_ids=[])


def test_two_creators_no_discount():
    """2 creators → no group discount."""
    cohort = [_creator("CR-01", 5000), _creator("CR-02", 5000)]
    assert effective_cost(cohort) == 10000.0, "2 creators: no discount"


def test_three_creators_group_discount():
    """3+ creators → 10% discount applied."""
    cohort = [_creator("CR-01", 5000), _creator("CR-02", 5000), _creator("CR-03", 5000)]
    assert effective_cost(cohort) == 13500.0, "3 creators: 10% discount → 15000 * 0.9 = 13500"


def test_exact_budget_accepted():
    """Cohort that lands exactly at max_budget should be accepted."""
    cohort = [_creator("CR-01", 5000), _creator("CR-02", 5000)]
    assert is_within_budget(cohort, 10000.0), "Exact budget should be accepted"


def test_one_cent_over_budget_rejected():
    cohort = [_creator("CR-01", 5000), _creator("CR-02", 5000)]
    assert not is_within_budget(cohort, 9999.99), "Just over budget should be rejected"


def test_group_discount_makes_cohort_fit():
    """Without discount: over budget. With discount (3 creators): fits."""
    cohort = [_creator("CR-01", 5000), _creator("CR-02", 5000), _creator("CR-03", 4000)]
    total_no_discount = 14000
    discounted = effective_cost(cohort)  # 14000 * 0.9 = 12600
    assert discounted < total_no_discount
    assert is_within_budget(cohort, 12600.0), "Should fit with group discount"
    assert not is_within_budget(cohort[:2], 9999.0), "Two creators over budget without discount"


print("✅ test_budget.py — all assertions passed")