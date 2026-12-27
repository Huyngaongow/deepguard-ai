"""Summarize a complete 2.10 TSV without counting repetitions as new labeled cases."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from statistics import median


def summarize(rows, cases, rounds):
    if rounds < 1 or not cases:
        raise ValueError("Expected cases and at least one round")
    labels = {c["id"]: (c["mode"], c["scenario"]) for c in cases}
    expected = {(i, case_id) for case_id in labels for i in range(1, rounds + 1)}
    actual = [(int(r["round"]), r["id"]) for r in rows]
    if len(actual) != len(expected) or set(actual) != expected:
        raise ValueError("Missing, duplicate or unexpected case/round")
    for row in rows:
        if (row["mode"], row["scenario"]) != labels[row["id"]]:
            raise ValueError("Unexpected mode or label")

    ok = [r for r in rows if r["outcome"] == "ok"]
    latency = {}
    for mode in ("text", "url", "ocr", "qr", "all"):
        subset = [r for r in ok if mode == "all" or r["mode"] == mode]
        if not subset:
            continue
        timings = {}
        for field in ("report_ms", "lifecycle_ms"):
            values = sorted(int(r[field]) for r in subset)
            timings[field] = {
                "p50": median(values),
                "p95": values[math.ceil(0.95 * len(values)) - 1],
            }
        latency[mode] = {"n": len(subset), **timings}
    cases_by_outcome = {}
    for case_id, (mode, scenario) in labels.items():
        measured = [r for r in ok if r["id"] == case_id]
        codes = {r["codes"] for r in measured}
        if len(measured) != rounds:
            finding = "incomplete"
        elif len(codes) != 1:
            finding = "varies"
        else:
            finding = "flagged" if codes != {""} else "no_signal"
        cases_by_outcome[case_id] = {"mode": mode, "scenario": scenario, "finding": finding}
    counts = Counter((c["scenario"], c["finding"]) for c in cases_by_outcome.values())
    return {
        "completed": len(ok),
        "attempted": len(rows),
        "latency": latency,
        "unique_cases": {f"{s}/{f}": n for (s, f), n in sorted(counts.items())},
        "cases": cases_by_outcome,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    cases = json.loads(Path(__file__).with_name("workflow_cases.json").read_text(encoding="utf-8"))
    with args.results.open(encoding="utf-8", newline="") as f:
        summary = summarize(list(csv.DictReader(f, delimiter="\t")), cases, args.rounds)
    print(json.dumps(summary, indent=2))
    if summary["completed"] != summary["attempted"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
