"""Reproduce V1–V3 offline. Never use configured persistence or inference."""

import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["LLM_MODE"] = "mock"
import json
from pathlib import Path
from unittest.mock import patch
from scripts.evaluate import trial


def compare(versions=("v1", "v2", "v3"), folder="docs/testing/v3"):
    cases = json.loads(Path("cases.json").read_text(encoding="utf8"))
    out = Path(folder)
    out.mkdir(exist_ok=True, parents=True)
    report = []
    for version in versions:
        summary, rows = trial(cases, version, "mock")
        assert all(
            row["result"]["model"]["provider"] in ("rules", "simulated") for row in rows
        )
        fields = {k: 0 for k in ("authority", "need", "timeline", "budget")}
        quotes = total = 0
        for case, row in zip(cases, rows, strict=True):
            profile = row["result"]["profile"]
            for k in fields:
                fields[k] += int(profile[k] == case["expected"]["fields"][k])
            if version in ("v3", "v3_1"):
                t = case["raw"].get("enquiry") or case["raw"]["message"]["text"]
                for field, key in (
                    ("need", "requirement"),
                    ("budget", "budget"),
                    ("timeline", "timeline"),
                    ("decision_maker", "decision_maker"),
                ):
                    if profile[field] is not None:
                        total += 1
                        quote = profile[key + "_evidence"]
                        quotes += int(bool(quote and quote in t))
        summary.update(
            exact_matches=fields, evidence=[quotes, total] if total else None
        )
        print(version, summary["metrics"], fields, quotes, total, summary["failures"])
        report.append(summary)
        (out / (version + ".json")).write_text(
            json.dumps(rows, indent=2), encoding="utf8"
        )
    (out / "comparison.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return report


if __name__ == "__main__":
    with patch("socket.socket.connect", side_effect=AssertionError("offline only")):
        compare()
