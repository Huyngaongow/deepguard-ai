"""Validate deterministic agent output before it can contribute to a decision."""

from typing import Literal

from .content_agent import ContentSignals, analyze_content


class EvidenceMismatch(ValueError):
    """A claimed finding or coverage statement cannot be reproduced."""


def _evidence(report: ContentSignals, size: int) -> set[tuple[str, str, str, int, int]]:
    claims = set()
    for finding in report.findings:
        if not finding.spans:
            raise EvidenceMismatch("missing_location")
        for span in finding.spans:
            if not 0 <= span.start < span.end <= size:
                raise EvidenceMismatch("invalid_location")
            claims.add((finding.source, finding.code, finding.reason, span.start, span.end))
    return claims


def verify(kind: Literal["text", "url"], content: str, claimed: ContentSignals) -> ContentSignals:
    """Replay the local rules. This checks integrity, not real-world truth."""
    reference = analyze_content(kind, content)
    if claimed.model_dump(exclude={"findings"}) != reference.model_dump(exclude={"findings"}):
        raise EvidenceMismatch("inconsistent_summary")
    if _evidence(claimed, len(content)) != _evidence(reference, len(content)):
        raise EvidenceMismatch("inconsistent_evidence")
    # Never persist caller-supplied prose, order or repetitions.
    return reference
