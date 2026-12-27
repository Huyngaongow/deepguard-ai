import pytest

from benchmarks.summarize_workflow import summarize

CASES = [{"id": "a", "mode": "ocr", "scenario": "risk"}]


def rows(outcomes):
    return [
        {
            "id": "a",
            "round": str(i),
            "mode": "ocr",
            "scenario": "risk",
            "codes": codes,
            "outcome": status,
            "report_ms": 50 * i,
            "lifecycle_ms": 80 * i,
        }
        for i, (status, codes) in enumerate(outcomes, 1)
    ]


def test_repetitions_are_one_observation_for_quality():
    result = summarize(rows([("ok", "otp"), ("ok", "otp")]), CASES, 2)
    assert result["unique_cases"] == {"risk/flagged": 1}
    assert result["latency"]["ocr"]["report_ms"] == {"p50": 75, "p95": 100}


def test_missing_or_duplicate_round_cannot_inflate_result():
    sample = rows([("ok", "")])
    for malformed in (sample, sample * 2):
        with pytest.raises(ValueError):
            summarize(malformed, CASES, 2)


def test_failed_or_unstable_reading_is_not_a_negative_label():
    incomplete = summarize(rows([("ok", ""), ("error", "")]), CASES, 2)
    assert incomplete["completed"] == 1 and incomplete["unique_cases"] == {"risk/incomplete": 1}
    variable = summarize(rows([("ok", ""), ("ok", "otp")]), CASES, 2)
    assert variable["unique_cases"] == {"risk/varies": 1}
