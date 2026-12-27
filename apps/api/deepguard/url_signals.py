"""Offline URL inspection. Never resolve hosts or follow redirect parameters."""

import re
import unicodedata
from ipaddress import ip_address
from typing import Literal
from urllib.parse import unquote_plus

from pydantic import BaseModel, HttpUrl

from .text_signals import Signal

SHORTENERS = {"bit.ly", "tinyurl.com"}
REFERENCE_DOMAINS = {"vietcombank": "vietcombank.com.vn", "bidv": "bidv.com.vn"}
REDIRECT_KEYS = {"redirect", "redirect_uri", "redirect_url", "next", "returnurl", "url", "target"}
AUTHORITY = re.compile(r"(?i)^https?://([^/?#]+)")
# A deliberately limited comparison for the two reference names.
LOOKALIKES = str.maketrans({"0": "o", "1": "i", "і": "i", "е": "e", "о": "o", "а": "a", "с": "c"})


class UrlSignals(BaseModel):
    source: Literal["url-rules-v1"] = "url-rules-v1"
    offset_unit: Literal["unicode_code_point"] = "unicode_code_point"
    outcome: Literal["signals_found", "insufficient_evidence"]
    signals: list[Signal]


def parse_url(value: str) -> HttpUrl:
    authority = AUTHORITY.match(value)
    if not authority or "@" in authority[1] or re.search(r"[\s\\\x00-\x1f\x7f]", value):
        raise ValueError("Invalid URL")
    url = HttpUrl(value)
    host = (url.host or "").removesuffix(".")
    if (
        not host
        or len(host) > 253
        or any(not label or len(label) > 63 for label in host.split("."))
    ):
        raise ValueError("Invalid host")
    return url


def mixed_script(label: str) -> bool:
    scripts = {unicodedata.name(c, "").partition(" ")[0] for c in label if c.isalpha()}
    return len(scripts & {"LATIN", "CYRILLIC", "GREEK"}) > 1


def resembles_brand(host: str, unicode_host: str) -> bool:
    for brand, domain in REFERENCE_DOMAINS.items():
        if host == domain or host.endswith("." + domain):
            continue
        for label in unicode_host.split("."):
            parts = label.translate(LOOKALIKES).split("-")
            if brand in parts or "".join(parts) == brand:
                return True
    return False


def redirect_signal(value: str, host: str) -> Signal | None:
    # Split before decoding to keep encoded delimiters inside their original component.
    base, separator, query = value.partition("#")[0].partition("?")
    if not separator:
        return None
    offset = len(base) + 1
    for item in query.split("&"):
        key, _, target = item.partition("=")
        start = offset
        offset += len(item) + 1
        if unquote_plus(key).casefold() not in REDIRECT_KEYS:
            continue
        destination = unquote_plus(target)
        if destination.startswith("//"):
            destination = "https:" + destination
        try:
            nested = parse_url(destination)
        except ValueError:
            continue
        if (nested.host or "").removesuffix(".") != host:
            return Signal(
                code="external_target",
                start=start,
                end=start + len(key),
                reason="Tham số chứa URL tới máy chủ khác. Chưa xác minh có chuyển hướng thực tế.",
            )
    return None


def analyze_url(value: str) -> UrlSignals:
    url = parse_url(value)
    authority = AUTHORITY.match(value)
    assert authority and url.host
    host = url.host.removesuffix(".")
    unicode_host = (url.unicode_host() or host).removesuffix(".")
    # Keep brackets for IPv6. Explicit ports do not belong to the host evidence.
    raw_host = re.sub(r":\d*$", "", authority[1])
    start = authority.start(1)
    signals: list[Signal] = []

    def mark_host(code: str, reason: str) -> None:
        signals.append(Signal(code=code, start=start, end=start + len(raw_host), reason=reason))

    if url.scheme == "http":
        signals.append(
            Signal(
                code="plain_http",
                start=0,
                end=4,
                reason="Liên kết dùng HTTP. Không nên nhập thông tin nhạy cảm qua kết nối này.",
            )
        )
    try:
        ip_address(host.strip("[]"))
    except ValueError:
        if host in SHORTENERS and url.path and url.path != "/":
            mark_host("short_link", "Tên miền rút gọn có thể che đích cuối của liên kết.")
        if any(mixed_script(label) for label in unicode_host.split(".")):
            mark_host("mixed_script", "Một nhãn tên miền trộn các hệ chữ có ký tự dễ nhìn nhầm.")
        if resembles_brand(host, unicode_host):
            mark_host(
                "brand_mismatch",
                "Tên máy chủ giống tên ngân hàng nhưng nằm ngoài miền đối chiếu. "
                "Cần kiểm tra lại qua kênh chính thức.",
            )
    else:
        mark_host("ip_host", "Địa chỉ IP thay cho tên miền khiến việc nhận biết tổ chức khó hơn.")

    if redirect := redirect_signal(value, host):
        signals.append(redirect)
    return UrlSignals(
        outcome="signals_found" if signals else "insufficient_evidence", signals=signals
    )
