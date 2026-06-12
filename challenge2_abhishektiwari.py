"""
challenge2_abhishektiwari.py

Self-contained campaign optimizer submission.

The file contains:
1. A complete optimize_creator_cohort implementation.
2. The default creator dataset used by the project.
3. Unit tests that run with: python challenge2_abhishektiwari.py

Optimization rules implemented:
- Select a creator cohort that maximizes campaign score.
- Reject cohorts that exceed the maximum budget.
- Apply a 10% group discount only when more than 2 creators are selected.
- Reject cohorts containing any conflicting creator pair.
- Treat conflicts as bidirectional even if only one creator lists the conflict.
- Score creators using reach * (1 + Jaccard topic overlap).

This implementation uses exhaustive search because the assignment dataset is
small. For production-scale creator pools, this exact search should be replaced
with an ILP solver, branch-and-bound, or a budget-aware heuristic.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
import math
import unittest


GROUP_DISCOUNT_THRESHOLD = 2
GROUP_DISCOUNT_RATE = 0.90


@dataclass(frozen=True)
class Creator:
    """Creator record used by the optimizer."""

    id: str
    name: str
    reach: int
    cost: float
    topics: list[str]
    conflict_ids: list[str]


DEFAULT_CREATORS: list[Creator] = [
    Creator(
        id="CR-01",
        name="Alex Tech",
        reach=150000,
        cost=5000,
        topics=["tech", "python", "coding", "hardware"],
        conflict_ids=["CR-04"],
    ),
    Creator(
        id="CR-02",
        name="Sarah Beauty",
        reach=220000,
        cost=6500,
        topics=["fashion", "beauty", "makeup", "lifestyle"],
        conflict_ids=[],
    ),
    Creator(
        id="CR-03",
        name="Fit Dave",
        reach=180000,
        cost=4500,
        topics=["fitness", "wellness", "running", "nutrition"],
        conflict_ids=["CR-06"],
    ),
    Creator(
        id="CR-04",
        name="Tech Byte",
        reach=130000,
        cost=4000,
        topics=["tech", "gadgets", "hardware"],
        conflict_ids=["CR-01"],
    ),
    Creator(
        id="CR-05",
        name="Crypto Investor",
        reach=95000,
        cost=3000,
        topics=["finance", "investing", "crypto"],
        conflict_ids=[],
    ),
    Creator(
        id="CR-06",
        name="Healthy Elena",
        reach=160000,
        cost=5500,
        topics=["fitness", "yoga", "wellness", "lifestyle"],
        conflict_ids=["CR-03"],
    ),
]


def normalize_topics(topics: list[str]) -> list[str]:
    """Normalize topics for case-insensitive matching and remove empties."""

    seen: set[str] = set()
    normalized: list[str] = []

    for topic in topics:
        cleaned = str(topic).strip().lower()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            normalized.append(cleaned)

    return normalized


def validate_creators(creators: list[Creator]) -> None:
    """Fail fast on invalid creator input instead of returning misleading output."""

    if not creators:
        raise ValueError("At least one creator is required.")

    ids = [creator.id for creator in creators]
    if len(ids) != len(set(ids)):
        raise ValueError("Creator IDs must be unique.")

    for creator in creators:
        if creator.reach <= 0:
            raise ValueError(f"Creator {creator.id} must have positive reach.")
        if creator.cost <= 0:
            raise ValueError(f"Creator {creator.id} must have positive cost.")
        if not normalize_topics(creator.topics):
            raise ValueError(f"Creator {creator.id} must have at least one topic.")


def build_conflict_graph(creators: list[Creator]) -> dict[str, set[str]]:
    """
    Build a bidirectional conflict graph.

    Production data is not guaranteed to be symmetric. If A lists B, both A->B
    and B->A are enforced so unsafe cohorts cannot slip through.
    """

    graph: dict[str, set[str]] = {creator.id: set() for creator in creators}

    for creator in creators:
        for conflict_id in creator.conflict_ids:
            graph[creator.id].add(conflict_id)
            if conflict_id in graph:
                graph[conflict_id].add(creator.id)

    return graph


def is_valid_cohort(cohort: list[Creator], conflict_graph: dict[str, set[str]]) -> bool:
    """Return True only if no pair of creators conflicts."""

    ids = [creator.id for creator in cohort]

    for index, creator_id in enumerate(ids):
        conflicts = conflict_graph.get(creator_id, set())
        for other_id in ids[index + 1:]:
            if other_id in conflicts:
                return False

    return True


def effective_cost(cohort: list[Creator]) -> float:
    """
    Calculate campaign cost after the group discount.

    The discount affects only cost and budget validation. It does not reduce or
    increase campaign score.
    """

    total = sum(creator.cost for creator in cohort)
    if len(cohort) > GROUP_DISCOUNT_THRESHOLD:
        total *= GROUP_DISCOUNT_RATE
    return round(total, 2)


def jaccard_overlap(creator_topics: list[str], target_topics: list[str]) -> float:
    """Compute Jaccard similarity between creator topics and target topics."""

    creator_set = set(normalize_topics(creator_topics))
    target_set = set(normalize_topics(target_topics))
    union = creator_set | target_set

    if not union:
        return 0.0

    return len(creator_set & target_set) / len(union)


def creator_score(creator: Creator, target_topics: list[str]) -> float:
    """Score one creator using reach and topic overlap."""

    overlap = jaccard_overlap(creator.topics, target_topics)
    return creator.reach * (1.0 + overlap)


def cohort_score(cohort: list[Creator], target_topics: list[str]) -> float:
    """Campaign score is the sum of selected creator scores."""

    return sum(creator_score(creator, target_topics) for creator in cohort)


def optimize_creator_cohort(
    target_topics: list[str],
    max_budget: float,
    creators: list[Creator] | None = None,
) -> dict[str, float | list[str]]:
    """
    Return the highest-scoring valid creator cohort under budget.

    Args:
        target_topics: Campaign target topics.
        max_budget: Maximum allowed campaign cost after discounts.
        creators: Optional creator pool. Defaults to DEFAULT_CREATORS.

    Returns:
        A dictionary in the exact format required by the assessment:
        {
            "selected_creator_ids": [...],
            "total_actual_cost": float,
            "optimized_synergy_score": float
        }
        If no valid creator fits the budget, returns empty selection and zeroes.
    """

    if max_budget <= 0:
        raise ValueError("max_budget must be positive.")

    normalized_targets = normalize_topics(target_topics)
    if not normalized_targets:
        raise ValueError("At least one target topic is required.")

    creator_pool = list(creators or DEFAULT_CREATORS)
    validate_creators(creator_pool)

    conflict_graph = build_conflict_graph(creator_pool)
    best_cohort: list[Creator] = []
    best_cost = 0.0
    best_score = -1.0

    for size in range(1, len(creator_pool) + 1):
        for candidate in combinations(creator_pool, size):
            cohort = list(candidate)

            if not is_valid_cohort(cohort, conflict_graph):
                continue

            cost = effective_cost(cohort)
            if cost > max_budget:
                continue

            score = cohort_score(cohort, normalized_targets)

            # Tie-breakers make output deterministic:
            # 1. Higher score
            # 2. Lower cost
            # 3. More creators
            # 4. Lexicographically smaller ID list
            if _is_better(cohort, cost, score, best_cohort, best_cost, best_score):
                best_cohort = cohort
                best_cost = cost
                best_score = score

    if not best_cohort:
        return {
            "selected_creator_ids": [],
            "total_actual_cost": 0.0,
            "optimized_synergy_score": 0.0,
        }

    return {
        "selected_creator_ids": [creator.id for creator in best_cohort],
        "total_actual_cost": round(best_cost, 2),
        "optimized_synergy_score": round(best_score, 2),
    }


def _is_better(
    cohort: list[Creator],
    cost: float,
    score: float,
    best_cohort: list[Creator],
    best_cost: float,
    best_score: float,
) -> bool:
    """Deterministic ranking helper for candidate cohorts."""

    if score > best_score:
        return True
    if not math.isclose(score, best_score, rel_tol=0.0, abs_tol=1e-9):
        return False

    if cost < best_cost:
        return True
    if not math.isclose(cost, best_cost, rel_tol=0.0, abs_tol=1e-9):
        return False

    if len(cohort) > len(best_cohort):
        return True
    if len(cohort) != len(best_cohort):
        return False

    return [creator.id for creator in cohort] < [creator.id for creator in best_cohort]


class TestCampaignOptimizer(unittest.TestCase):
    """Unit tests bundled in this file as required by the upload prompt."""

    def test_effective_cost_no_discount_for_two_creators(self) -> None:
        cohort = [DEFAULT_CREATORS[0], DEFAULT_CREATORS[1]]
        self.assertEqual(effective_cost(cohort), 11500.0)

    def test_effective_cost_applies_discount_for_three_or_more(self) -> None:
        cohort = [DEFAULT_CREATORS[0], DEFAULT_CREATORS[1], DEFAULT_CREATORS[2]]
        self.assertEqual(effective_cost(cohort), 14400.0)

    def test_bidirectional_conflict_is_enforced(self) -> None:
        a = Creator("A", "A", 100, 10, ["tech"], ["B"])
        b = Creator("B", "B", 100, 10, ["tech"], [])
        graph = build_conflict_graph([a, b])
        self.assertFalse(is_valid_cohort([a, b], graph))

    def test_topic_score_case_insensitive(self) -> None:
        creator = Creator("A", "A", 100, 10, ["Tech", "Hardware"], [])
        self.assertEqual(creator_score(creator, ["tech", "hardware"]), 200.0)

    def test_no_valid_cohort_when_budget_too_low(self) -> None:
        result = optimize_creator_cohort(["tech", "hardware"], 2500)
        self.assertEqual(result["selected_creator_ids"], [])
        self.assertEqual(result["total_actual_cost"], 0.0)
        self.assertEqual(result["optimized_synergy_score"], 0.0)

    def test_low_budget_selects_single_best_affordable_creator(self) -> None:
        result = optimize_creator_cohort(["finance", "investing", "crypto"], 3000)
        self.assertEqual(result["selected_creator_ids"], ["CR-05"])
        self.assertEqual(result["total_actual_cost"], 3000.0)
        self.assertEqual(result["optimized_synergy_score"], 190000.0)

    def test_medium_budget_expected_project_output(self) -> None:
        result = optimize_creator_cohort(
            ["tech", "hardware", "fitness", "wellness", "lifestyle"],
            14000,
        )
        self.assertEqual(result["selected_creator_ids"], ["CR-02", "CR-03", "CR-04"])
        self.assertEqual(result["total_actual_cost"], 13500.0)
        self.assertEqual(result["optimized_synergy_score"], 652261.9)

    def test_high_budget_expected_project_output(self) -> None:
        result = optimize_creator_cohort(
            [
                "tech",
                "hardware",
                "gadgets",
                "fitness",
                "wellness",
                "running",
                "nutrition",
                "yoga",
                "lifestyle",
                "fashion",
                "beauty",
                "makeup",
                "finance",
                "investing",
                "crypto",
                "python",
                "coding",
                "sports",
                "health",
                "productivity",
            ],
            50000,
        )
        self.assertEqual(result["selected_creator_ids"], ["CR-01", "CR-02", "CR-03", "CR-05"])
        self.assertEqual(result["total_actual_cost"], 17100.0)
        self.assertEqual(result["optimized_synergy_score"], 769250.0)

    def test_high_budget_conflicting_creators_not_selected_together(self) -> None:
        result = optimize_creator_cohort(
            ["tech", "hardware", "fitness", "wellness", "lifestyle"],
            999999,
        )
        selected = set(result["selected_creator_ids"])
        self.assertFalse({"CR-01", "CR-04"}.issubset(selected))
        self.assertFalse({"CR-03", "CR-06"}.issubset(selected))
        self.assertEqual(result["selected_creator_ids"], ["CR-01", "CR-02", "CR-05", "CR-06"])
        self.assertEqual(result["total_actual_cost"], 18000.0)
        self.assertEqual(result["optimized_synergy_score"], 775357.14)

    def test_validation_rejects_duplicate_creator_ids(self) -> None:
        creators = [
            Creator("A", "One", 100, 10, ["tech"], []),
            Creator("A", "Two", 200, 20, ["fitness"], []),
        ]
        with self.assertRaises(ValueError):
            optimize_creator_cohort(["tech"], 100, creators)


if __name__ == "__main__":
    unittest.main(verbosity=2)
