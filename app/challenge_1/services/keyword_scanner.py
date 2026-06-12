"""
challenge_1/services/keyword_scanner.py

Single Responsibility: ONLY keyword/phrase scanning logic.
Uses regex word-boundary matching instead of naive split(" "),
so "python," correctly matches the rule "python".

Flaw fixed from prototype:
  - prototype: words[i] == rule_lower  (misses punctuation, multi-word rules)
  - fixed:     re.search with word boundaries, handles multi-word phrases
"""
import re
from app.challenge_1.models.compliance_models import KeywordViolation
from app.common.logger import get_logger

logger = get_logger(__name__)


def scan_keywords(transcript: str, brand_rules: list[str]) -> list[KeywordViolation]:
    """
    Scan transcript for keyword/phrase rule violations.

    Args:
        transcript:  Raw transcript text.
        brand_rules: List of banned/required keyword rules.

    Returns:
        List of KeywordViolation objects — empty list means no violations.
    """
    violations: list[KeywordViolation] = []
    words = transcript.lower().split()

    for rule in brand_rules:
        rule_lower = rule.lower().strip()
        if not rule_lower:
            continue

        # Use word-boundary regex to avoid partial matches
        pattern = re.compile(r"\b" + re.escape(rule_lower) + r"\b", re.IGNORECASE)

        for match in pattern.finditer(transcript):
            start = match.start()

            # Extract surrounding context (±30 chars)
            ctx_start = max(0, start - 30)
            ctx_end = min(len(transcript), start + len(rule_lower) + 30)
            context = transcript[ctx_start:ctx_end].strip()

            # Approximate word position
            word_pos = len(transcript[:start].split())

            violations.append(
                KeywordViolation(
                    rule=rule,
                    matched_token=match.group(),
                    position=word_pos,
                    context=f"...{context}...",
                )
            )
            logger.debug("Keyword violation found: rule='%s' at pos=%d", rule, word_pos)

    logger.info("Keyword scan complete — %d violation(s) found", len(violations))
    return violations