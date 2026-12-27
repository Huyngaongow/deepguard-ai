import pytest

from deepguard.content_agent import analyze_content
from deepguard.evidence import EvidenceMismatch
from deepguard.risk import RULES, Policy, assess
from deepguard.text_signals import RULES as TEXT_RULES

MESSAGE = "🔎 Gửi OTP cho tôi. http://example.invalid"


def evaluate(value):
    return assess("text", value, analyze_content("text", value)).assessment


@pytest.mark.parametrize(
    ("points", "expected"),
    [
        (0, "low"),
        (19, "low"),
        (20, "suspicious"),
        (49, "suspicious"),
        (50, "high"),
        (79, "high"),
        (80, "very_high"),
        (100, "very_high"),
    ],
)
def test_thresholds(points, expected):
    assert Policy().classify(points) == expected


@pytest.mark.parametrize("points", [-1, 101])
def test_out_of_range(points):
    with pytest.raises(ValueError):
        Policy().classify(points)


def test_invalid_thresholds():
    with pytest.raises(ValueError):
        Policy((20, 20, 80))


def test_abstain_is_distinct_from_low():
    empty = evaluate("Cảm ơn bạn.")
    partial = evaluate("Gửi OTP. https://a..b.invalid")
    assert empty.state == "insufficient_evidence" and empty.candidate_score is None
    assert partial.state == "partial" and partial.candidate_score is None
    assert partial.evidence_groups == 1
    low = evaluate("http://example.invalid")
    assert low.candidate_level == "low" and low.score is None and low.level is None


def test_repeated_and_correlated_rules_do_not_stack():
    claimed = analyze_content("text", MESSAGE)
    claimed.findings[0].spans *= 2
    claimed.findings *= 2
    verified = assess("text", MESSAGE, claimed)
    assert len(verified.findings) == 2 and len(verified.findings[0].spans) == 1
    assert verified.assessment == evaluate(MESSAGE + " " + MESSAGE)
    correlated = evaluate("http://192.0.2.1/")
    assert correlated.contributions == {"address": 15}
    assert evaluate("Gửi OTP. Chuyển tiền ngay!").candidate_score == 100


@pytest.mark.parametrize(
    "change",
    [
        "source",
        "code",
        "reason",
        "negative",
        "empty",
        "outside",
        "shifted",
        "missing",
        "coverage",
        "outcome",
        "links",
        "agent",
    ],
)
def test_reject_tampering(change):
    report = analyze_content("text", MESSAGE)
    finding = report.findings[0]
    if change in ("source", "code", "reason"):
        setattr(finding, change, "untrusted")
    elif change == "negative":
        finding.spans[0].start = -1
    elif change == "empty":
        finding.spans = []
    elif change == "outside":
        finding.spans[0].end = len(MESSAGE) + 1
    elif change == "shifted":
        finding.spans[0].start += 1
    elif change == "missing":
        report.findings.pop()
    elif change == "coverage":
        report.coverage = "partial"
    elif change == "outcome":
        report.outcome = "insufficient_evidence"
    elif change == "agent":
        report.agent = "unknown"
    else:
        report.links_checked = 0
    with pytest.raises(EvidenceMismatch):
        assess("text", MESSAGE, report)


def test_weights_cover_every_text_rule():
    assert {key for source, key in RULES if source == "vi-rules-v1"} == {r.code for r in TEXT_RULES}
    assert all(0 < weight <= 100 for _, weight in RULES.values())
