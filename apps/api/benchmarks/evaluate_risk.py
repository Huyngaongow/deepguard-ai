"""Offline policy sensitivity check on synthetic scenarios only."""

import csv
from itertools import product
from pathlib import Path

from deepguard.content_agent import analyze_content
from deepguard.risk import LEVELS, Policy, assess


def load_cases():
    samples = {"dev": [], "check": []}
    groups = {}
    seen = set()
    with Path(__file__).with_name("risk_cases.tsv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            split, group, kind, target, content = (
                row[k] for k in ("split", "group", "kind", "target", "content")
            )
            if (
                split not in samples
                or kind not in ("text", "url")
                or target not in (*LEVELS, "abstain")
                or not content.strip()
                or groups.setdefault(group, split) != split
                or content.casefold() in seen
            ):
                raise ValueError(f"Invalid or overlapping case in {group}")
            seen.add(content.casefold())
            claims = analyze_content(kind, content)
            result = assess(kind, content, claims).assessment
            samples[split].append((group, target, result.candidate_score))
    return samples


def evaluate(policy, cases):
    errors = []
    abstained = 0
    for group, target, score in cases:
        predicted = "abstain" if score is None else policy.classify(score)
        abstained += predicted == "abstain"
        if predicted != target:
            errors.append((group, target, predicted))
    return {
        "total": len(cases),
        "matched": len(cases) - len(errors),
        "abstained": abstained,
        "errors": errors,
    }


def tune(dev):
    # Only dev labels influence selection. Prefer the baseline on ties.
    base = Policy().thresholds

    def rank(values):
        matches = evaluate(Policy(values), dev)["matched"]
        distance = sum(abs(a - b) for a, b in zip(values, base, strict=True))
        return -matches, distance

    return Policy(min(product((15, 20, 25), (40, 45, 50, 55), (70, 75, 80, 85)), key=rank))


if __name__ == "__main__":
    samples = load_cases()
    for policy in (Policy(), tune(samples["dev"])):
        print("thresholds", policy.thresholds)
        for split, cases in samples.items():
            print(split, evaluate(policy, cases))
