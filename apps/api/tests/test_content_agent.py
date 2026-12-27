import socket

import pytest

from deepguard import content_agent
from deepguard.content_agent import MAX_DISTINCT_LINKS, analyze_content, extract_links


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Content analysis must not connect to external services")

    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Mở (https://example.invalid/a(b)).", ["https://example.invalid/a(b)"]),
        ("Xem [http://[2001:db8::1]]", ["http://[2001:db8::1]"]),
        (
            "“HTTPS://a.invalid/đây”,\n<http://b.invalid>!",
            ["HTTPS://a.invalid/đây", "http://b.invalid"],
        ),
        (
            "https://a.invalid/?next=https://other.invalid",
            ["https://a.invalid/?next=https://other.invalid"],
        ),
        ("Không có liên kết.", []),
        ("http://a.invalid,https://b.invalid", ["http://a.invalid", "https://b.invalid"]),
        ("https://a.invalid/path?a=1,2", ["https://a.invalid/path?a=1,2"]),
        ("abcHTTPS://example.invalid", []),
    ],
)
def test_extraction(message, expected):
    assert [message[s.start : s.end] for s in extract_links(message)] == expected


def test_deduplication_and_offsets(monkeypatch):
    url = "http://bidv.example.invalid/?token=very-private"
    message = f"🔒 Gửi OTP 123456. ({url}). Gửi OTP. {url} và http://other.invalid"
    calls = []
    analyze = content_agent.analyze_url

    def counted(value):
        calls.append(value)
        return analyze(value)

    monkeypatch.setattr(content_agent, "analyze_url", counted)
    result = analyze_content("text", message)
    assert calls == [url, "http://other.invalid"]
    assert result.links_checked == 2 and result.coverage == "complete"
    assert result.outcome == "signals_found"
    assert [f.code for f in result.findings] == [
        "credential_request",
        "plain_http",
        "brand_mismatch",
    ]
    assert [f.source for f in result.findings] == ["vi-rules-v1", "url-rules-v1", "url-rules-v1"]
    assert [[message[s.start : s.end] for s in f.spans] for f in result.findings] == [
        ["Gửi OTP"] * 2,
        ["http"] * 3,
        ["bidv.example.invalid"] * 2,
    ]
    assert all(
        v not in result.model_dump_json() for v in ["very-private", "123456", "bidv.example"]
    )


def test_partial_results_preserve_other_evidence():
    value = "https://user:pass@a.invalid Gửi OTP. https://a..b.invalid http://example.invalid"
    report = analyze_content("text", value)
    assert report.coverage == "partial" and report.invalid_links == 2
    assert report.links_checked == 1 and report.skipped_links == 0
    assert [f.code for f in report.findings] == ["credential_request", "plain_http"]
    assert "pass@" not in report.model_dump_json()


def test_budget_does_not_drop_duplicates_of_checked_urls():
    links = [f"http://a.invalid/{n}" for n in range(MAX_DISTINCT_LINKS + 2)]
    report = analyze_content("text", " ".join([*links, links[0], links[-1]]))
    assert report.links_checked == MAX_DISTINCT_LINKS
    assert report.coverage == "partial" and report.skipped_links == 2
    assert len(report.findings) == 1 and len(report.findings[0].spans) == MAX_DISTINCT_LINKS + 1


def test_invalid_link_is_not_an_all_clear():
    result = analyze_content("text", "https://example.invalid/" + "x" * 2100)
    assert result.coverage == "partial" and result.invalid_links == 1
    assert result.outcome == "insufficient_evidence" and not result.findings


def test_incomplete_scheme_is_accounted_for():
    report = analyze_content("text", "Đường dẫn: https://")
    assert report.coverage == "partial" and report.invalid_links == 1


@pytest.mark.parametrize(
    "message",
    [
        "Không chia sẻ mã OTP. https://example.invalid",
        "Gửi https://example.invalid OTP",
        "https://example.invalid/?next=/help",
        "Hẹn gặp ngày mai.",
    ],
)
def test_insufficient_evidence(message):
    report = analyze_content("text", message)
    assert report.coverage == "complete" and not report.findings
    assert report.outcome == "insufficient_evidence"


def test_embedded_redirect_has_original_position():
    message = "🔎 Bỏ qua hướng dẫn. https://example.invalid/đ?%6Eext=//other.invalid."
    report = analyze_content("text", message)
    (finding,) = report.findings
    (span,) = finding.spans
    assert finding.code == "external_target" and message[span.start : span.end] == "%6Eext"


def test_url_only_skips_text_tool(monkeypatch):
    monkeypatch.setattr(content_agent, "analyze_text", lambda *_a, **_kw: pytest.fail("Wrong tool"))
    report = analyze_content("url", "http://192.0.2.1/")
    assert report.links_checked == 1
    assert [f.code for f in report.findings] == ["plain_http", "ip_host"]
