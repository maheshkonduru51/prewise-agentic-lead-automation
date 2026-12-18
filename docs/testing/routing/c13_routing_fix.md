# C13 routing fix · offline verification

## Defect and replay

The [original Groq C13 report](../live/c13_groq_v3_1.md) recorded a 0.50 extraction estimate and a zero commercial score. Applying the former confidence gate in memory predicted human review before the Cold parking branch. The original run created no review record. The mock response had 0.75 confidence and therefore concealed the defect.

test_saved_groq_response reads the original JSON from that report and passes it through the V3.1 parser, qualification, scoring and transaction code in disposable SQLite. The source message is unchanged. No inference occurs.

|Measure|Original prediction|Offline replay after fix|
|---|---|---|
|Need, budget, timeline, authority|Unknown|Unknown|
|Raw and adjusted extraction confidence|0.50 / 0.50|0.50 / 0.50|
|Intent evidence|Not separately assessed|Just browsing|
|Intent and decision confidence|Unavailable|0.90 / 0.90|
|Commercial score|0 COLD|0 COLD|
|Route|Review|Park|
|Resulting state|No record written|SCORED|
|Reviews, outbox entries, follow-ups, bookings|None executed|None created|

## Decision contract

The event result and audit detail contain a decision object. extraction_confidence mirrors the validated qualification. model.raw_confidence and model.adjusted_confidence retain provider estimates when available. intent_confidence rates evidence of intent and can be null if there is no separate signal. decision_confidence is the estimate compared with the unchanged 0.65 floor. These are policy heuristics without statistical calibration.

1. Opt-out suppresses outreach, including later enquiries from recognized identities.
2. Safety flags, human requests and injection take precedence. Identity conflicts, qualification failures, terminal states and previous handovers keep their safeguards.
3. A full-message, case-insensitive match to the supported browsing, research or exploration phrases, with no validated requirement, timeline, budget or uncertainty and a Cold classification, supports silent parking at 0.90. The matched span is copied from the input. This decision needs no contact information and cannot authorize outreach.
4. Mixed browsing language, conflicting purchase cues or recognized ambiguity cap decision confidence at 0.40. Otherwise use extraction confidence. Values below 0.65 go to human review. Exactly 0.65 passes the confidence gate.
5. Apply unchanged scoring and action policies, including existing follow-up caps. No score or confidence is raised to authorize a message.

The playground and lead detail show the last workflow explanation and confidence components for new decisions. Old receipts replay their stored decisions. Use a fresh event ID to exercise the changed policy. Decisions are auditable per event. No migration is required.

## Verification

Run python -m pytest tests/backend/test_routing.py -q, python -m pytest -q, npm --prefix frontend run build and python -m tests.frontend.browser_test in mock mode with DATABASE_URL=sqlite://. The browser uses its own temporary SQLite file.

- 27 routing regressions passed, including the saved Groq fixture, low-confidence browsing without contact, purchasing context, uncertainty, contradiction, complaints, legal threats, abuse, human requests, injection, opt-out, review holds, provider outage and 0.649 versus 0.65 boundaries.
- 112 total tests passed with zero failures. TypeScript and Vite passed with a roughly 711 kB minified JS chunk warning. Chrome exercised four routes, the new C13 explanation and six views at 1440, 820 and 390 px.
- [V3.1 mock summary](comparison.json) and [raw results](v3_1.json) cover 36 unchanged events. Classification, routing, Hot recall, labelled field match, identity and safety checks each reached 100% on these fixtures. All 42 evidence spans appeared in the source. Mock C13 retains 0.75 extraction confidence and parks independently of the saved 0.50 regression.

The detector recognizes a bounded set of English phrases. Extra wording, embedded contacts and mixed purchase statements may increase reviews. Exact matching cannot resolve sarcasm, unstated context or all language variants. The independent high confidence applies only to safe parking. No new live inference or production write was used.
