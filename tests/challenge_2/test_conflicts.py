"""
tests/challenge_2/test_conflicts.py
Tests for bidirectional conflict enforcement.
"""
from app.challenge_2.models.optimizer_models import Creator
from app.challenge_2.core.conflict_checker import build_conflict_graph, is_valid_cohort


def _make_creator(cid: str, conflicts: list[str]) -> Creator:
    return Creator(id=cid, name=cid, reach=100000, cost=5000, topics=["tech"], conflict_ids=conflicts)


def test_direct_conflict_rejected():
    """A lists B — they cannot be in the same cohort."""
    a = _make_creator("CR-01", ["CR-04"])
    b = _make_creator("CR-04", [])
    graph = build_conflict_graph([a, b])
    assert not is_valid_cohort([a, b], graph), "CR-01 and CR-04 should conflict"


def test_reverse_conflict_also_rejected():
    """B lists A but A does not list B — still must be rejected (bidirectional rule)."""
    a = _make_creator("CR-03", [])
    b = _make_creator("CR-06", ["CR-03"])
    graph = build_conflict_graph([a, b])
    assert not is_valid_cohort([a, b], graph), "Reverse conflict should also be enforced"


def test_no_conflict_accepted():
    a = _make_creator("CR-01", [])
    b = _make_creator("CR-02", [])
    graph = build_conflict_graph([a, b])
    assert is_valid_cohort([a, b], graph), "Non-conflicting creators should be accepted"


def test_three_creators_one_conflict():
    a = _make_creator("CR-01", ["CR-04"])
    b = _make_creator("CR-02", [])
    c = _make_creator("CR-04", [])
    graph = build_conflict_graph([a, b, c])
    assert not is_valid_cohort([a, b, c], graph), "Should reject cohort containing conflicting pair"
    assert is_valid_cohort([a, b], graph), "Non-conflicting subset should be accepted"


print("✅ test_conflicts.py — all assertions passed")