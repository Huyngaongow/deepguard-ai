import socket

import pytest

from deepguard.analyses import Submission
from deepguard.url_signals import analyze_url


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("URL inspection must stay offline")

    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)


@pytest.mark.parametrize(
    ("url", "codes"),
    [
        ("HTTP://example.invalid/path", ["plain_http"]),
        ("http://192.0.2.1:8080/", ["plain_http", "ip_host"]),
        ("https://127.1/", ["ip_host"]),
        ("https://[2001:db8::1]:8443/", ["ip_host"]),
        ("https://BIT.LY./test", ["short_link"]),
        ("https://tinyurl.com/test", ["short_link"]),
        ("https://bidv.com.vn.example.invalid/", ["brand_mismatch"]),
        ("https://VIETC0MBANK-login.example.invalid/", ["brand_mismatch"]),
        ("https://b1dv.invalid/", ["brand_mismatch"]),
        ("https://vіetcombank.invalid/", ["mixed_script", "brand_mismatch"]),
        ("https://xn--vetcombank-x2i.invalid/", ["mixed_script", "brand_mismatch"]),
        ("https://example.invalid/?next=//other.invalid", ["external_target"]),
        ("https://example.invalid/?next=/ok&next=https://other.invalid", ["external_target"]),
    ],
)
def test_findings(url, codes):
    result = analyze_url(url)
    assert result.outcome == "signals_found"
    assert [s.code for s in result.signals] == codes
    assert all(0 <= s.start < s.end <= len(url) and s.reason for s in result.signals)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.bidv.com.vn./",
        "https://online.vietcombank.com.vn/",
        "https://tiếngviệt.invalid/",
        "https://example.invalid/@user?name=bidv.com.vn",
        "https://bit.ly.example.invalid/bit.ly",
        "https://bit.ly/",
        "https://example.invalid/#?next=https://other.invalid",
        "https://example.invalid/?next=https://EXAMPLE.invalid./return",
        "https://example.invalid/?url=relative/path",
        "https://example.invalid/?url=https%3A%2F%2F",
        "https://example.invalid/?q=x%26next%3Dhttps://other.invalid",
    ],
)
def test_no_evidence_is_not_a_safety_verdict(url):
    result = analyze_url(url)
    assert result.outcome == "insufficient_evidence" and result.signals == []


@pytest.mark.parametrize(
    "url",
    [
        "https://@example.invalid/",
        "https://user:password@example.invalid",
        "https://a..b.invalid",
        "https://" + ("a" * 64) + ".invalid",
        "https:///missing",
        "file:///tmp/test",
        "https://a.invalid/\n",
        "https://example.invalid:70000",
        "https://example.invalid/" + ("a" * 2084),
    ],
)
def test_validation(url):
    with pytest.raises(ValueError):
        Submission(kind="url", content=url)


def test_original_positions_and_redaction():
    url = "http://[2001:db8::1]:80/🔐?token=private&%6Eext=https%3A%2F%2Fother.invalid"
    result = analyze_url(url)
    assert [url[s.start : s.end] for s in result.signals] == ["http", "[2001:db8::1]", "%6Eext"]
    assert all(
        secret not in result.model_dump_json()
        for secret in ["private", "other.invalid", "2001:db8", "%6Eext"]
    )
