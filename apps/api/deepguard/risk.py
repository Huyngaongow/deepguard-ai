"""Experimental ordinal risk index. Only the explicit public projection may leave the API."""

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from .content_agent import ContentSignals
from .evidence import EvidenceMismatch, verify

# Weights are engineering hypotheses, not probabilities or validated severity labels.
# Correlated findings in the same family contribute only the highest weight.
RULES = {
    ("vi-rules-v1", "credential_request"): ("credentials", 65),
    ("vi-rules-v1", "urgent_transfer"): ("pressure", 40),
    ("vi-rules-v1", "account_threat"): ("pressure", 25),
    ("vi-rules-v1", "bank_claim"): ("identity", 15),
    ("vi-rules-v1", "job_fee"): ("financial_offer", 45),
    ("vi-rules-v1", "guaranteed_return"): ("financial_offer", 35),
    ("url-rules-v1", "mixed_script"): ("identity", 25),
    ("url-rules-v1", "brand_mismatch"): ("identity", 45),
    ("url-rules-v1", "ip_host"): ("address", 15),
    ("url-rules-v1", "plain_http"): ("address", 10),
    ("url-rules-v1", "short_link"): ("destination", 10),
    ("url-rules-v1", "external_target"): ("destination", 15),
}
LEVELS = ("low", "suspicious", "high", "very_high")


@dataclass(frozen=True)
class Policy:
    thresholds: tuple[int, int, int] = (20, 50, 80)

    def __post_init__(self) -> None:
        a, b, c = self.thresholds
        if not 0 < a < b < c <= 100:
            raise ValueError("Thresholds must be strictly increasing within 1..100")

    def classify(self, score: int) -> str:
        if not 0 <= score <= 100:
            raise ValueError("Index outside 0..100")
        return LEVELS[sum(score >= limit for limit in self.thresholds)]


class Assessment(BaseModel):
    version: Literal["risk-experiment-v1"] = "risk-experiment-v1"
    state: Literal["insufficient_evidence", "partial", "awaiting_calibration"]
    evidence_groups: int = Field(ge=0)
    # Never return internal points, thresholds or experimental labels.
    score: None = None
    level: None = None


class Experiment(Assessment):
    contributions: dict[str, int]
    candidate_score: int | None = Field(ge=0, le=100)
    candidate_level: Literal["low", "suspicious", "high", "very_high"] | None


class VerifiedResult(ContentSignals):
    assessment: Experiment


def assess(
    kind: Literal["text", "url"], content: str, claimed: ContentSignals, policy: Policy = Policy()
) -> VerifiedResult:
    report = verify(kind, content, claimed)
    groups: dict[str, int] = {}
    for finding in report.findings:
        rule = RULES.get((finding.source, finding.code))
        if rule is None:
            raise EvidenceMismatch("unmapped_rule")
        family, weight = rule
        groups[family] = max(groups.get(family, 0), weight)

    points = None
    if report.coverage == "partial":
        state = "partial"
    elif not groups:
        state = "insufficient_evidence"
    else:
        state = "awaiting_calibration"
        points = min(100, sum(groups.values()))
    assessment = Experiment(
        state=state,
        evidence_groups=len(groups),
        contributions=groups,
        candidate_score=points,
        candidate_level=policy.classify(points) if points is not None else None,
    )
    return VerifiedResult(**report.model_dump(), assessment=assessment)
