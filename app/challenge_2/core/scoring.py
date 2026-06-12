"""
challenge_2/core/scoring.py
Single Responsibility: ONLY synergy score calculation.

Formula (per spec):
  jaccard        = |creator.topics ∩ target_topics| / |creator.topics ∪ target_topics|
  creator_score  = creator.reach * (1.0 + jaccard)
  raw_cohort_score = sum(creator_score for each creator in cohort)

Note: score uses actual costs, NOT discounted costs.
"""
from app.challenge_2.models.optimizer_models import Creator
from app.common.logger import get_logger

logger = get_logger(__name__)


def jaccard_overlap(creator_topics: list[str], target_topics: list[str]) -> float:
    """
    Compute Jaccard similarity between creator topics and campaign target topics.
    Returns 0.0 if union is empty (no topics at all).
    """
    a = set(t.lower() for t in creator_topics)
    b = set(t.lower() for t in target_topics)
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def creator_synergy_score(creator: Creator, target_topics: list[str]) -> float:
    """Per-creator score contribution."""
    j = jaccard_overlap(creator.topics, target_topics)
    score = creator.reach * (1.0 + j)
    logger.debug("Creator %s | jaccard=%.4f | score=%.2f", creator.id, j, score)
    return score


def cohort_synergy_score(cohort: list[Creator], target_topics: list[str]) -> float:
    """Sum of all creator score contributions in the cohort."""
    return sum(creator_synergy_score(c, target_topics) for c in cohort)