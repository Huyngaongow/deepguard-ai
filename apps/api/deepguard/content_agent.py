"""Offline Content & Link agent. Input is data only, never a tool instruction."""

import re
from collections.abc import Iterator
from typing import Literal

from pydantic import BaseModel

from .text_signals import Signal, analyze_text
from .url_signals import UrlSignals, analyze_url

MAX_DISTINCT_LINKS = 20
LINK = re.compile(r"""(?i)(?<![\w+.-])https?://(?:(?![,;]https?://)[^\s<>"“”‘’\x60])*""")
CLOSING = {")": "(", "]": "[", "}": "{"}
TRAILING = ".,;:!?…。，！；？'"


class Span(BaseModel):
    start: int
    end: int


class Finding(BaseModel):
    source: str
    code: str
    reason: str
    spans: list[Span]


class ContentSignals(BaseModel):
    agent: Literal["content-link-v1"] = "content-link-v1"
    offset_unit: Literal["unicode_code_point"] = "unicode_code_point"
    outcome: Literal["signals_found", "insufficient_evidence"]
    coverage: Literal["complete", "partial"]
    links_checked: int
    invalid_links: int
    skipped_links: int
    findings: list[Finding]


def extract_links(value: str) -> Iterator[Span]:
    """Trim sentence punctuation and unmatched closing brackets, preserving IPv6."""
    for match in LINK.finditer(value):
        raw = match.group()
        excess = {c: raw.count(c) - raw.count(opener) for c, opener in CLOSING.items()}
        end = match.end()
        while end > match.start():
            last = value[end - 1]
            if excess.get(last, 0) > 0:
                excess[last] -= 1
            elif last not in TRAILING:
                break
            end -= 1
        yield Span(start=match.start(), end=end)


def analyze_content(kind: Literal["text", "url"], content: str) -> ContentSignals:
    """Select the relevant tools, rebase evidence and aggregate by rule and source."""
    grouped: dict[tuple[str, str], Finding] = {}

    def collect(source: str, signals: list[Signal], offset: int = 0) -> None:
        for signal in signals:
            key = (source, signal.code)
            if key not in grouped:
                grouped[key] = Finding(
                    source=source, code=signal.code, reason=signal.reason, spans=[]
                )
            grouped[key].spans.append(Span(start=offset + signal.start, end=offset + signal.end))

    if kind == "url":
        links = [Span(start=0, end=len(content))]
    else:
        links = list(extract_links(content))
        masked = list(content)
        for link in links:
            # Preserve code point offsets and prevent a phrase from spanning a URL.
            masked[link.start : link.end] = "." * (link.end - link.start)
        text = analyze_text("".join(masked), all_matches=True)
        collect(text.source, text.signals)

    cache: dict[str, UrlSignals] = {}
    invalid: set[str] = set()
    skipped: set[str] = set()
    for link in links:
        raw = content[link.start : link.end]
        if raw in invalid:
            continue
        if raw not in cache:
            if len(cache) + len(invalid) >= MAX_DISTINCT_LINKS:
                skipped.add(raw)
                continue
            try:
                cache[raw] = analyze_url(raw)
            except ValueError:
                invalid.add(raw)
                continue
        report = cache[raw]
        collect(report.source, report.signals, link.start)

    return ContentSignals(
        coverage="partial" if invalid or skipped else "complete",
        outcome="signals_found" if grouped else "insufficient_evidence",
        links_checked=len(cache),
        invalid_links=len(invalid),
        skipped_links=len(skipped),
        findings=sorted(grouped.values(), key=lambda finding: finding.spans[0].start),
    )
