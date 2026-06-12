"""
challenge_2/core/conflict_checker.py
Single Responsibility: ONLY bidirectional conflict enforcement.

Rule: if A lists B OR B lists A, they cannot coexist in a cohort.
Future datasets are not guaranteed to be symmetric, so we enforce both directions.
"""
from app.challenge_2.models.optimizer_models import Creator
from app.common.logger import get_logger

logger = get_logger(__name__)


def build_conflict_graph(creators: list[Creator]) -> dict[str, set[str]]:
    """
    Build a bidirectional conflict adjacency map.
    {creator_id: set_of_conflicting_ids}
    """
    graph: dict[str, set[str]] = {c.id: set() for c in creators}

    for creator in creators:
        for conflict_id in creator.conflict_ids:
            graph[creator.id].add(conflict_id)
            if conflict_id in graph:
                graph[conflict_id].add(creator.id)

    logger.debug("Conflict graph built: %s", {k: list(v) for k, v in graph.items()})
    return graph


def is_valid_cohort(
    cohort: list[Creator],
    conflict_graph: dict[str, set[str]],
) -> bool:
    """
    Return True if no two creators in the cohort conflict with each other.
    O(n^2) per cohort is acceptable for the small assignment dataset.
    """
    ids = [c.id for c in cohort]
    for i, cid in enumerate(ids):
        conflicts = conflict_graph.get(cid, set())
        for other_id in ids[i + 1:]:
            if other_id in conflicts:
                logger.debug("Conflict detected: %s <-> %s", cid, other_id)
                return False
    return True
