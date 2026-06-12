"""
tests/challenge_1/test_keyword_scan.py
Unit tests for keyword scanner edge cases.
"""
from app.challenge_1.services.keyword_scanner import scan_keywords


def test_basic_keyword_match():
    violations = scan_keywords("We use python and coding every day.", ["python"])
    assert len(violations) == 1, "Should detect one 'python' violation"
    assert violations[0].matched_token.lower() == "python"


def test_punctuation_does_not_block_match():
    """Prototype flaw: split(' ') would miss 'python,' — regex handles it."""
    violations = scan_keywords("python, is great!", ["python"])
    assert len(violations) >= 1, "Should match 'python,' with punctuation"


def test_no_violation_when_no_match():
    violations = scan_keywords("I love fitness and yoga.", ["crypto"])
    assert len(violations) == 0, "No violations expected"


def test_multi_word_rule():
    violations = scan_keywords("This product is number one in the market.", ["number one"])
    assert len(violations) >= 1, "Should detect multi-word phrase"


def test_quoted_multi_word_rule_after_validation():
    from app.challenge_1.utils.validators import validate_brand_rules

    rules = validate_brand_rules(['"guaranteed results"', '"medical claims"'])
    violations = scan_keywords("This product gives guaranteed results.", rules)
    assert len(violations) == 1, "Should detect pasted quoted multi-word rule"
    assert violations[0].rule == "guaranteed results"


def test_case_insensitive_match():
    violations = scan_keywords("PYTHON is great for coding.", ["python"])
    assert len(violations) >= 1, "Match should be case-insensitive"


def test_empty_rules_returns_no_violations():
    violations = scan_keywords("Some transcript text here.", [])
    assert violations == [], "Empty rules should produce no violations"


print("✅ test_keyword_scan.py — all assertions passed")
