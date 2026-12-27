import pytest

from deepguard.content_agent import analyze_content
from deepguard.response_agent import ADVICE, EXPLANATIONS, RECOVERY, render_text, respond
from deepguard.risk import RULES, assess


def generate(value):
    signals = analyze_content("text", value)
    assessment = assess("text", value, signals).assessment
    return respond("completed", signals, assessment, len(value)).report


def test_coverage_of_all_rules():
    codes = {code for _, code in RULES}
    assert set(EXPLANATIONS) == codes
    assert set.union(*(keys for keys, _ in ADVICE)) == codes


@pytest.mark.parametrize(
    ("message", "action"),
    [
        ("Gửi OTP cho tôi", "Giữ kín OTP"),
        ("Chuyển tiền ngay", "Tạm dừng chuyển tiền"),
        ("Tài khoản sẽ bị khóa", "ứng dụng ngân hàng"),
        ("Đặt cọc trước khi nhận việc", "Không nạp tiền"),
        ("Cam kết lợi nhuận", "đầu tư"),
        ("http://example.invalid/", "Không nhập thông tin"),
    ],
)
def test_context_specific_action(message, action):
    report = generate(message)
    assert report.state == "awaiting_calibration"
    assert action in report.actions[0]
    assert report.evidence and report.limitations


@pytest.mark.parametrize("status", ["queued", "running", "failed", "cancelled", "completed"])
def test_no_verified_result(status):
    response = respond(status, None, None, 0)
    assert response.report is None and response.message


def test_insufficient_information():
    report = generate("Hẹn gặp ngày mai.")
    assert report.state == "insufficient_evidence" and not report.evidence
    assert "Chưa đủ bằng chứng" in report.summary and report.actions
    assert "Dấu hiệu phát hiện" not in render_text(report)


@pytest.mark.parametrize("prefix", ["", "Gửi OTP. "])
def test_incomplete(prefix):
    report = generate(prefix + "https://a..b.invalid")
    assert report.state == "partial" and report.invalid_links == 1
    assert "một phần" in report.summary
    assert any("liên kết" in action for action in report.actions)
    assert bool(report.evidence) == bool(prefix)


def test_export_redaction_and_deduplication():
    message = "🔒 Gửi OTP 123456. http://bidv.example.invalid/?token=private"
    report = generate(message)
    assert len(set(report.actions)) == len(report.actions)
    assert report.actions[-1] == RECOVERY
    assert len(report.actions) == 4
    assert report.evidence[0].spans[0].start == 2
    output = render_text(report)
    assert "3–9" in output
    for field in [
        "123456",
        "bidv.example",
        "private",
        "candidate",
        "score",
        "level",
        "contributions",
    ]:
        assert field not in output + report.model_dump_json()


def test_do_not_echo_untrusted_reasons():
    message = "Gửi mã xác thực"
    signals = analyze_content("text", message)
    assessment = assess("text", message, signals).assessment
    signals.findings[0].reason = "private"
    report = respond("completed", signals, assessment, len(message)).report
    assert "private" not in render_text(report) + report.model_dump_json()


@pytest.mark.parametrize("mutation", ["source", "code", "span", "state", "count", "coverage"])
def test_inconsistent_reports_are_rejected(mutation):
    message = "Gửi OTP"
    signals = analyze_content("text", message)
    assessment = assess("text", message, signals).assessment
    if mutation in ("source", "code"):
        setattr(signals.findings[0], mutation, "untrusted")
    elif mutation == "span":
        signals.findings[0].spans[0].end = len(message) + 1
    elif mutation == "state":
        assessment.state = "partial"
    elif mutation == "count":
        assessment.evidence_groups += 1
    else:
        signals.coverage = "partial"
    with pytest.raises(ValueError):
        respond("completed", signals, assessment, len(message))
