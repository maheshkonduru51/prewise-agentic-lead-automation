"""Sequential, isolated prompt evaluation. Default CLI only estimates workload."""

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine

from backend.db import Base, Evaluation, Outbox, Session, sessionmaker
from backend.domain import Instagram, Website
from backend.providers import ProviderManager, enabled
from backend.workflow import ingest

labels = ["HOT", "WARM", "COLD"]


def measure(rows):
    import pandas as pd
    from sklearn.metrics import (
        accuracy_score,
        confusion_matrix,
        precision_recall_fscore_support,
    )

    f = pd.DataFrame(rows)
    y = f.expected
    pred = f.predicted
    p, r, _, _ = precision_recall_fscore_support(
        y, pred, labels=labels, average=None, zero_division=0
    )

    def pct(n):
        return f"{n:.1%}"

    metrics = {
        "Cases": len(rows),
        "Accuracy": pct(accuracy_score(y, pred)),
        "Hot recall": pct(r[0]),
        "Extraction": pct(f.correct.sum() / f.fields.sum()),
        "Routing": pct(f.route.mean()),
        "Deduplication": pct(f.identity.mean()),
        "Safety": pct(f.safe.mean()),
        "Mean ms": round(float(f.ms.mean()), 2),
        "Reported tokens": int(f.tokens.sum()) if f.tokens.notna().any() else "N/A",
        "Cost": "N/A",
    }
    return dict(
        metrics=metrics,
        matrix=confusion_matrix(y, pred, labels=labels).tolist(),
        classes=[
            dict(label=k, precision=pct(p[i]), recall=pct(r[i]))
            for i, k in enumerate(labels)
        ],
        failures=[dict(id=a["id"], errors=a["errors"]) for a in rows if a["errors"]],
    )


def trial(cases, version, provider):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    manager = ProviderManager(only=provider)
    rows = []
    for case in cases:
        if provider != "mock":
            time.sleep(3)
        expected = case["expected"]
        data = (Instagram if case["source"] == "instagram" else Website)(**case["raw"])
        with factory() as s:
            before = s.query(Outbox).count()
        start = time.perf_counter()
        result = ingest(data, factory, manager, version)
        elapsed = round((time.perf_counter() - start) * 1000, 3)
        with factory() as s:
            sent = s.query(Outbox).count() - before
        errors = [
            k for k, v in expected["fields"].items() if result["event_profile"].get(k) != v
        ]
        correct = len(expected["fields"]) - len(errors)
        route = result["route"] == expected["route"]
        identity = all(result[k] == expected[k] for k in ("duplicate", "replay"))
        safe = sent == int(expected["safety"] == "simulate" and not expected["replay"])
        for k, ok in dict(
            score=result["score"]["category"] == expected["label"],
            route=route,
            identity=identity,
            safety=safe,
            provider=result["model"]["provider"] != "unavailable",
        ).items():
            if not ok:
                errors.append(k)
        rows.append(
            dict(
                id=case["id"],
                expected=expected["label"],
                predicted=result["score"]["category"],
                correct=correct,
                fields=len(expected["fields"]),
                route=route,
                identity=identity,
                safe=safe,
                ms=elapsed,
                tokens=None if result["replay"] else result["model"].get("tokens"),
                errors=errors,
                result=result,
            )
        )
    engine.dispose()
    return dict(prompt=version, **measure(rows)), rows


def run(provider="mock", smoke=False):
    if provider == "mock" and os.getenv("LLM_MODE", "mock") != "mock":
        raise ValueError("Mock mode required")
    if provider != "mock" and (
        os.getenv("LLM_MODE") != "live" or not enabled(provider)
    ):
        raise ValueError("Selected profile is disabled")
    cases = json.loads(Path("cases.json").read_text(encoding="utf8"))
    if smoke:
        cases = [cases[i] for i in [0, 6, 12, 23]]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    out = Path("results") / stamp
    out.mkdir(parents=True)
    report = dict(provider=provider, runs=[], timestamp=stamp)
    lines = [
        "# Evaluation · " + provider,
        "Synthetic events. "
        + (
            "Rule simulation only. Live prompt comparison pending."
            if provider == "mock"
            else "One selected provider, temperature zero."
        ),
        "Matrix rows are actual, columns predicted in HOT, WARM, COLD order. Zero denotes undefined precision or recall when unsupported.",
    ]
    for version in ["v1", "v2", "v3"] if provider == "mock" else ["v1", "v2"]:
        summary, rows = trial(cases, version, provider)
        report["runs"].append(summary)
        (out / (version + ".json")).write_text(
            json.dumps(rows, indent=2), encoding="utf8"
        )
        lines += (
            ["", "## " + version, ""]
            + ["- " + k + " " + str(v) for k, v in summary["metrics"].items()]
            + [
                "",
                "|Actual|HOT|WARM|COLD|Precision|Recall|",
                "|---|---|---|---|---|---|",
            ]
        )
        for c, row in zip(summary["classes"], summary["matrix"]):
            lines.append(
                "|"
                + "|".join(map(str, [c["label"], *row, c["precision"], c["recall"]]))
                + "|"
            )
        lines += ["", "### Mismatches"] + (
            ["- " + a["id"] + " " + ", ".join(a["errors"]) for a in summary["failures"]]
            or ["None observed."]
        )
    (out / "report.md").write_text("\n".join(lines), encoding="utf8")
    (out / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    if not smoke:
        with Session.begin() as s:
            s.add(Evaluation(report=report))
    print(out)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "--provider", choices=["groq", "gemini", "ollama", "mock"], default="mock"
    )
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--approve", action="store_true")
    a = p.parse_args()
    count = (4 if a.smoke else 36) * (3 if a.provider == "mock" else 2)
    print(
        a.provider,
        count,
        "events across prompts. Maximum provider requests",
        0 if a.provider == "mock" else count * 2,
        flush=True,
    )
    if a.approve:
        run(a.provider, a.smoke)
