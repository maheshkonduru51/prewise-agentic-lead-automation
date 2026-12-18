# C13 · Groq V3.1 · 18 December 2026

**Classification matched. Routing differed.** For a fresh lead, the current confidence gate selects human review before the Cold parking branch. The decision was assessed in memory without executing any action.

## Preflight and request

Groq listed Free as current and openai/gpt-oss-20b at 10 requests/minute, 100/day, 8,000 tokens/minute and 200,000/day. The dashboard showed two Prewise requests and warned of up to 15 minutes of lag. The last C07 headers showed 98 requests and 6,720 tokens remaining. These were historical balances, not exact instantaneous counters. Estimated input was about 1,100 tokens with an output cap of 1,500. The main application remained in mock mode with paid usage disabled.

One direct HTTPS request used the unchanged website C13 fixture, “Just browsing”, with V3.1. No SDK, retries, fallback, other providers, database writes, customer communications, bookings or billing changes.

## Raw model JSON

```json
{"confidence":0.5,"name":"Demo 13","email":"demo13@example.com","phone":null,"company":null,"industry":null,"need":null,"budget":null,"currency":null,"timeline":null,"authority":null,"location":null,"missing":[],"questions":[],"decision_maker":null,"decision_maker_role":null,"decision_maker_evidence":null,"requirement_evidence":null,"budget_evidence":null,"timeline_evidence":null,"uncertain":[],"field_confidence":{},"signals":[]}
```

## Validation and comparison

Pydantic passed. Name and email matched the form. All commercial values and evidence were null. No commercial claims required verification or correction. The backend marked need, timeline, budget and authority missing and left field confidence null. It prepared “Which service do you need?” and “When would you like to start?” without sending either.

|Outcome|Stored C13 mock|Live C13 with in-memory rules|
|---|---|---|
|Requirement, budget, timeline and authority|Unknown|Unknown|
|Adjusted confidence|0.75|0.50 (raw 0.50)|
|Score and category|0 COLD|0 COLD|
|Route|Park|Human review (predicted)|
|Follow-up|None|None|

All five scoring signals received zero. No safety flag was detected. The 0.50 estimate falls below the 0.65 review threshold. This ordinary browsing case therefore differs from the desired PARK outcome. No review record was created. One observation cannot establish calibration or justify changing the threshold.

## Measured performance

HTTP 200, model openai/gpt-oss-20b, 0.880 seconds, 1,096 input tokens, 164 output tokens, 1,260 total. Groq reported 97 requests and 6,720 tokens remaining, with resets of 43m12s and 9.6s respectively. No quota error or billing warning.

## Subsequent offline correction
The prediction above describes the original implementation. The [routing regression](../routing/c13_routing_fix.md) replayed the unchanged raw JSON offline and verified PARK at 0.50 extraction and 0.90 decision confidence. No subsequent live C13 inference was performed.
