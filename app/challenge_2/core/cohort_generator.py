"""
challenge_2/core/cohort_generator.py

Brute-force subset enumeration over all 2^n subsets.
Guaranteed globally optimal for small n (dataset here: n=6).

SCALABILITY NOTE:
  Current approach: O(2^n) — fine for n ≤ ~20.
  For hundreds of creators, switch to:
    - Dynamic Programming (0/1 knapsack variant) for budget constraint: O(n × W)
    - OR greedy heuristic (sort by score/cost ratio) for fast approximate solution
    - OR ILP (Integer Linear Programming) via PuLP/OR-Tools for exact solution at scale
    - Conflict constraints map naturally to graph coloring / independent set problem
      (NP-hard in general, but practical with branch-and-bound for sparse conflict graphs)
"""
from itertools import combinations
from app.challenge_2.models.optimizer_models import Creator
from app.challenge_2.core.conflict_checker import build_conflict_graph, is_valid_cohort
from app.challenge_2.core.scoring import cohort_synergy_score
from app.challenge_2.core.budget_calculator import effective_cost, is_within_budget
from app.common.logger import get_logger

logger = get_logger(__name__)


def find_best_cohort(
    creators: list[Creator],
    target_topics: list[str],
    max_budget: float,
) -> tuple[list[Creator], float, float]:
    """
    Enumerate all non-empty subsets, apply constraints, return best cohort.

    Returns:
        (best_cohort, effective_cost, synergy_score)
        Returns ([], 0.0, 0.0) if no valid cohort exists within budget.
    """
    conflict_graph = build_conflict_graph(creators)
    best_cohort: list[Creator] = []
    best_score: float = -1.0
    best_cost: float = 0.0

    total_subsets = 0
    valid_subsets = 0

    for size in range(1, len(creators) + 1):
        for cohort in combinations(creators, size):
            cohort_list = list(cohort)
            total_subsets += 1

            # Constraint 1: No conflicts (bidirectional)
            if not is_valid_cohort(cohort_list, conflict_graph):
                continue

            # Constraint 2: Within budget (with group discount applied)
            if not is_within_budget(cohort_list, max_budget):
                continue

            valid_subsets += 1

            # Objective: maximize synergy score
            score = cohort_synergy_score(cohort_list, target_topics)
            if score > best_score:
                best_score = score
                best_cohort = cohort_list
                best_cost = effective_cost(cohort_list)

    logger.info(
        "Cohort search complete — total=%d valid=%d best_score=%.2f",
        total_subsets, valid_subsets, best_score,
    )
    return best_cohort, best_cost, best_score