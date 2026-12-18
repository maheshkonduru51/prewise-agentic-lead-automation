"""Deterministic intent evidence for the no-outreach decision only."""

import re
from backend.rules import R

LOW = re.compile(
    r"(?:i(?:['’]m| am)\s+)?(?:just|only)\s+(?:browsing|looking around|exploring|researching)"
    r"(?:\s+for now)?(?:[,.!\s]+(?:i(?:['’]m| am)\s+)?not (?:interested in )?buying(?: yet| right now)?)?",
    re.I,
)
CONFLICT = re.compile(
    r"\b(?:not (?:buying|interested|ready)|don['’]t (?:want|need)|do not (?:want|need)|no plans to buy)\b",
    re.I,
)
PURCHASE = re.compile(
    r"\b(?:buy|purchase|hire|order|book|need|quote|urgent(?:ly)?|asap|today)\b", re.I
)
AMBIGUOUS = re.compile(
    r"\b(?:not sure|unsure|undecided|can['’]t decide|cannot decide|maybe)\b", re.I
)


def assess(x, q, category):
    text = x.enquiry.strip()
    # A qualified phrase inside a longer request cannot authorize silent parking.
    match = LOW.fullmatch(text.rstrip(" .!,"))
    explicit = bool(
        match
        and match[0] in x.enquiry
        and category == "COLD"
        and not (q.need or q.timeline or q.budget or q.uncertain)
    )
    mixed = bool(LOW.search(text) and not explicit)
    conflicting = bool(CONFLICT.search(text) and PURCHASE.search(text))
    intent = "unresolved"
    quote = None
    intent_confidence = None
    decision = q.confidence
    explanation = "Use validated extraction confidence for normal routing."
    if explicit:
        intent = "explicit low commercial intent"
        quote = match[0]
        intent_confidence = decision = 0.90
        explanation = "The entire enquiry expresses browsing without a purchase request. Independent intent evidence supports parking only."
    elif mixed or conflicting or AMBIGUOUS.search(text):
        intent = "ambiguous or conflicting intent"
        intent_confidence = 0.40
        decision = min(decision, intent_confidence)
        explanation = "The message leaves intent unresolved or combines browsing with other requests."
    elif q.need:
        intent = "service enquiry"
        quote = (
            q.requirement_evidence
            if q.requirement_evidence and q.requirement_evidence in text
            else None
        )
        intent_confidence = q.confidence if quote else None
    elif category == "COLD":
        explanation = (
            "No qualifying service request. Apply the standard confidence threshold."
        )
    if decision < R["min_confidence"]:
        explanation += f" Decision confidence {decision:.0%} is below the {R['min_confidence']:.0%} threshold."
    return dict(
        intent=intent,
        intent_evidence=quote,
        extraction_confidence=q.confidence,
        intent_confidence=intent_confidence,
        decision_confidence=decision,
        explanation=explanation,
    )
