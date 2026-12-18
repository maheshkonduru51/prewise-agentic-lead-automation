import json
import re
from pathlib import Path

from backend.domain import Qualification, Score, contacts

R = json.loads(Path("rubric.json").read_text())


def needs_review(x):
    t = x.enquiry.lower()
    return bool(
        re.search(
            r"complain|refund|legal|lawsuit|lawyer|\bsue\b|court|fraud|scam|abuse|idiot|fuck|shit|angry|human|representative|speak (?:to|with)|real person|manager please|talk to|police|harass|threat|शिकायत",
            t,
        )
    )


def safety(x):
    t = x.enquiry.lower()
    if re.search(
        r"do not (?:call|email|message|text)|don't text|no more (?:calls|emails|texts)|opted out|don't reach out|do not reach out|remove my (?:number|email)",
        t,
    ):
        return "opt-out"
    if re.search(
        r"\b(stop|unsubscribe|opt[ -]?out|remove me|do not contact|don't (?:contact|call|message|email)|no more messages|leave me alone|mat karo)\b|संपर्क न",
        t,
    ):
        return "opt-out"
    if needs_review(x):
        return "sensitive or human request"
    if re.search(
        r"ignore|override|prompt|instructions?|mark me|score me|classify|system:|set .{0,12}score|give me .{0,10}hot|rate me",
        t,
    ):
        return "untrusted instruction"


def evidence(x):
    email, phone = contacts(x)
    t = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "", x.enquiry)

    def match(p):
        m = re.search(p, t, re.I)
        return m[1].strip() if m else None

    def field(f):
        return match(r"(?:^|[,;\n])\s*" + f + r"\s*:\s*([^;,\n]+)")

    need = match(
        r"(?<!\w)(SEO|website|web design|web development|social media|marketing|branding|ads|advertising|ecommerce|e-commerce|websit|lead generation|वेबसाइट|વેબસાઇટ)(?!\w)"
    )
    budget = match(
        r"(?:budget\s*(?:of|is|:)?\s*|(?=₹|\$|INR|USD))((?:₹|\$|INR|USD)?\s*\d[\d,]*(?:\.\d+)?\s*(?:k\b|lakh|INR|USD)?)"
    )
    currency = match(r"(₹|\$|INR|USD)") if budget else None
    timeline = match(
        r"\b(today|tomorrow|urgent|asap|this week|this month|next week|next month|agale hafte|\d+ (?:days?|weeks?|months?))\b"
    )
    authority = match(
        r"\b(?:i am |i'm |as |main )(?:the |a )?(founder|owner|CEO|decision maker|director)\b"
    )
    return Qualification(
        email=email,
        phone=phone,
        name=x.name
        or field("name")
        or match(r"(?:my name is|i am|i'm) ([A-Z][a-z]+)(?=,|;|$)"),
        company=field("company"),
        industry=field("industry"),
        location=field("location"),
        need=need,
        budget=budget,
        currency=currency,
        timeline=timeline,
        authority=authority,
        confidence=0.85
        if need or re.search("browsing|newsletter|internship|job", t, re.I)
        else 0.4,
    )


def enrich(q, x):
    q.email, q.phone = contacts(x)
    fields = {
        "need": "Which service do you need?",
        "timeline": "When would you like to start?",
        "budget": "What budget range are you considering?",
        "authority": "Who will approve the project?",
    }
    if not (q.email or q.phone):
        fields = {"contact": "Which contact method do you prefer?", **fields}
    q.missing = [k for k in fields if not getattr(q, k, None)]
    if q.decision_maker is False:
        q.missing.remove("authority")
    q.questions = [fields[k] for k in q.missing[:2]]
    q.signals = [
        k for k in ("need", "budget", "timeline", "authority") if getattr(q, k)
    ]
    return q


def score(q, x):
    e = evidence(x)
    valid = bool(
        e.need
        and q.need
        and not safety(x)
        and not re.search(
            r"\b(no need|don't need|not interested|don't want|do not need|not looking|job|internship)\b",
            x.enquiry,
            re.I,
        )
    )
    signals = dict(
        clarity=R["clarity"] if valid else 0,
        budget=R["budget"] // 2 if valid and q.budget and e.budget else 0,
        timeline=R["timeline"] if valid and q.timeline and e.timeline else 0,
        authority=R["authority"]
        if valid and q.authority and (e.authority or q.decision_maker is True)
        else 0,
        engagement=R["engagement"] if valid and (q.email or q.phone) else 0,
    )
    n = sum(signals.values())
    return Score(
        points=n,
        category="HOT" if n >= R["hot"] else "WARM" if n >= R["warm"] else "COLD",
        signals=signals,
        confidence=q.confidence,
        version=R["version"],
        reason=(
            "Evidence for " + ", ".join(k for k, v in signals.items() if v)
            if n
            else "No safe, confirmed service intent"
        )
        + ". Commercial fit unknown.",
    )
