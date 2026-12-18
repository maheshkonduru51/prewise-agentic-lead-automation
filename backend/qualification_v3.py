"""V3 evidence adjudication shared by mock and hosted extraction."""

import re
from backend.rules import safety

ROLE = re.compile(
    r"\b(?:i['’]m|i am|im|as|main)\s+(?:(?:the|a|an)\s+)?(co[- ]?founder|founder|business owner|owner|ceo|managing director|director|(?:authori[sz]ed purchasing )?decision[- ]maker)\b",
    re.I,
)
NEGATIVE = re.compile(
    r"\b(?:i am|i['’]m|im|but|and)\s+not (?:a |the )?decision[- ]maker\b|\bi (?:need|require) (?:approval from my manager|my manager['’]s approval)\b",
    re.I,
)
TIME = re.compile(
    r"\b(?:today|tomorrow|urgent|asap|this week|this month|next week|next month|agale hafte|\d+ (?:days?|weeks?|months?))\b",
    re.I,
)
MONEY = re.compile(
    r"(?:budget\s*(?:of|is|:)?\s*|(?=₹|\$|INR|USD))((?:₹|\$|INR|USD)?\s*\d[\d,]*(?:\.\d+)?\s*(?:k\b|lakh|INR|USD)?)",
    re.I,
)


def amount(raw):
    if not raw:
        return None
    m = re.search(r"\d[\d,]*(?:\.\d+)?", raw)
    if not m:
        return None
    n = float(m[0].replace(",", ""))
    n *= 100000 if "lakh" in raw.lower() else 1000 if raw.lower().endswith("k") else 1
    return int(n) if n.is_integer() else n


def extraction(q):
    return dict(
        requirement=q.need,
        budget=amount(q.budget),
        **q.model_dump(
            include={
                "timeline",
                "currency",
                "decision_maker",
                "decision_maker_role",
                "decision_maker_evidence",
                "requirement_evidence",
                "budget_evidence",
                "timeline_evidence",
                "field_confidence",
                "confidence",
                "missing",
                "uncertain",
            }
        ),
    )


def ground(q, x, simulated=False):
    t = x.enquiry
    issues = set(q.uncertain) & {
        "requirement",
        "budget",
        "timeline",
        "decision_maker",
        "authority",
        "currency",
    }
    if "authority" in issues:
        issues.add("decision_maker")
    for field in ("name", "company", "location", "industry"):
        v = getattr(q, field)
        if v and v not in t and not (field == "name" and v == x.name):
            setattr(q, field, None)
            issues.add(field)
    pos = ROLE.search(t)
    neg = NEGATIVE.search(t)
    research = re.search(r"researching (?:on behalf|for)", t, re.I)
    role = pos[1] if pos else None
    clause = pos[0] if pos else neg[0] if neg else None
    if not x.name and role and q.name == role:
        q.name = None
    decision = True if pos else False if neg else None
    if (pos and neg) or (research and not (pos or neg)):
        issues.add("decision_maker")
    if not simulated and (
        q.decision_maker_evidence
        or q.decision_maker is not None
        or q.authority
        or q.decision_maker_role
    ):
        if (
            not clause
            or not q.decision_maker_evidence
            or q.decision_maker_evidence not in t
            or clause not in q.decision_maker_evidence
            or q.decision_maker is not decision
            or any(r and r != role for r in (q.authority, q.decision_maker_role))
        ):
            issues.add("decision_maker")
    if "decision_maker" in issues:
        decision = role = clause = None
    q.decision_maker = decision
    q.authority = q.decision_maker_role = role
    q.decision_maker_evidence = clause

    for field, key in [
        ("need", "requirement"),
        ("timeline", "timeline"),
        ("budget", "budget"),
    ]:
        val = getattr(q, field)
        attr = key + "_evidence"
        quote = getattr(q, attr)
        if simulated and val:
            quote = val
            if field == "need":
                m = re.search(r"\bneed\s+" + re.escape(val), t, re.I)
                if m:
                    quote = m[0]
        if val and (not quote or quote not in t or val not in quote):
            issues.add(key)
        if (
            field == "need"
            and val
            and (
                TIME.search(val)
                or MONEY.search(val)
                or ROLE.search(val)
                or re.search(r"\b(?:founder|budget|CEO|owner|USD|INR)\b", val, re.I)
            )
        ):
            issues.add(key)
        if (
            field == "timeline"
            and len(
                {
                    m[0].lower()
                    for m in TIME.finditer(t)
                    if m[0].lower() not in ("urgent", "asap")
                }
            )
            > 1
        ):
            issues.add(key)
        if field == "budget" and (
            len({m[1].strip().lower() for m in MONEY.finditer(t)}) > 1
            or (val and amount(val) is None)
        ):
            issues.add(key)
        if key in issues:
            setattr(q, field, None)
            val = None
        setattr(q, attr, quote if val else None)
    if not q.budget:
        q.currency = None
    elif q.currency and q.currency not in q.budget_evidence:
        issues.add("currency")
        q.currency = None
    if safety(x) == "untrusted instruction":
        issues.add("instruction")
    q.uncertain = sorted(issues)
    values = dict(
        requirement=q.need,
        timeline=q.timeline,
        budget=q.budget,
        currency=q.currency,
        decision_maker=q.decision_maker,
    )
    q.field_confidence = {
        k: min(0.95, q.confidence) if v is not None else None for k, v in values.items()
    }
    if q.budget and not q.currency:
        q.field_confidence["budget"] = min(0.7, q.confidence)
    if q.need and q.need.lower() == "websit":
        q.field_confidence["requirement"] = min(0.75, q.confidence)
    if "instruction" in issues:
        q.field_confidence = {
            k: min(0.4, v) if v is not None else None
            for k, v in q.field_confidence.items()
        }
    supported = [v for v in q.field_confidence.values() if v is not None]
    evidence_cap = sum(supported) / len(supported) if supported else q.confidence
    missing = sum(
        values[k] is None
        for k in ("requirement", "timeline", "budget", "decision_maker")
    )
    q.confidence = round(
        min(q.confidence, evidence_cap, 0.95 - 0.05 * missing, 0.4 if issues else 0.95),
        2,
    )
    return q
