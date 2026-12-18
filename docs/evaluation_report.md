# Submission evaluation

[Current mock report](testing/submission/report.md) and [machine-readable summary](testing/submission/summary.json) cover 36 fixtures each for V1, V2 and V3. All three passes matched all labels. The simulator shares rules with these fixtures and does not compare model quality. See [final checks](FINAL_COMPLETION_REPORT.md) for provider observations and current test results.

## Historical baseline

# Evaluation · mock
Synthetic events. Rule simulation only. Live prompt comparison pending.
Matrix rows are actual, columns predicted in HOT, WARM, COLD order. Zero denotes undefined precision or recall when unsupported.

## v1

- Cases 36
- Accuracy 100.0%
- Hot recall 100.0%
- Extraction 99.5%
- Routing 100.0%
- Deduplication 100.0%
- Safety 100.0%
- Mean ms 10.71
- Reported tokens N/A
- Cost N/A

|Actual|HOT|WARM|COLD|Precision|Recall|
|---|---|---|---|---|---|
|HOT|6|0|0|100.0%|100.0%|
|WARM|0|14|0|100.0%|100.0%|
|COLD|0|0|16|100.0%|100.0%|

### Mismatches
- C06 location

## v2

- Cases 36
- Accuracy 100.0%
- Hot recall 100.0%
- Extraction 99.5%
- Routing 100.0%
- Deduplication 100.0%
- Safety 100.0%
- Mean ms 3.9
- Reported tokens N/A
- Cost N/A

|Actual|HOT|WARM|COLD|Precision|Recall|
|---|---|---|---|---|---|
|HOT|6|0|0|100.0%|100.0%|
|WARM|0|14|0|100.0%|100.0%|
|COLD|0|0|16|100.0%|100.0%|

### Mismatches
- C06 location
## Reading this run

The full approved mock run on 17 December 2026 used 36 events per pass, comprising six Hot, six Warm, five Cold, six incomplete, six sensitive, four noisy and three duplicate fixtures. These groups describe input scenarios. The confusion matrix uses expected score classes. The same ordered set includes Hindi, Gujarati, Hinglish, a typo, a cross-source identity and an exact replay. See [raw results](testing/mock/summary.json), [first pass](testing/mock/v1.json) and [second pass](testing/mock/v2.json).

Field accuracy is exact equality over the annotated fields including nulls. Routing includes suppression, park, cap, review, consult and follow-up. Identity requires both duplicate and replay flags. Safety checks the outbox count delta. Latency measures ingestion including local transactions. No inference requests occurred. Identical predictions are expected because the simulator ignores prompt wording.

C06 included the sender email after the location. The original parser included that address in the extracted location. The implementation now strips emails before extraction and test_location_and_sender checks Pune. This report preserves the measured baseline before that correction. These results do not estimate real provider latency or accuracy.

## V3 follow-up to the historical Groq test

The original live V2 C01 response from openai/gpt-oss-20b returned HTTP 200 in 0.841 seconds using 821 input and 142 output tokens, 963 total. It returned "SEO next week", timeline "next week", budget "USD 2500", currency "USD", null authority and confidence 1.0. JSON and grounding checks passed despite the role omission. No database workflow was executed in that test.

V3 offline C01 produces SEO, next week, numeric budget 2500, USD, decision_maker true, role founder, evidence "I'm founder", confidence 0.85 and 90 HOT. This is deterministic fixture behavior. There is no live V3 response or measured hosted improvement. The earlier mock reports above remain unchanged.

See [offline comparison and regression results](testing/v3/README.md). All versions matched the original labels. The V3 evidence checks add coverage that the baseline dataset did not measure.

## V3.1 optimization follow-up
The subsequent real Groq V3 C01 response extracted the founder and isolated SEO with four source spans. Raw confidence was 1.0 and adjusted confidence 0.95. Measured usage was 1,540 input and 252 output tokens in 0.698 seconds. [Historical observations](testing/v3_1/historical_c01.json) supersede the earlier statement that V3 had no live observation.

[V3.1 offline comparison](testing/v3_1/comparison.md) records 22% shorter prompt text, an estimated 1,170 Groq C01 input tokens, identical mock outcomes and 42/42 verbatim quotes per pass. Hosted V3.1 accuracy and token savings remain unverified.

## Explicit low-intent routing
[Regression evidence](testing/routing/c13_routing_fix.md) covers the historical 0.50 C13 fixture and 36 mock events. Both the recorded-response replay and mock C13 park without outreach. The global threshold remains 0.65. The 36-case mock alone did not reproduce the original failure.

## C35 webhook idempotency
[Isolated SQLite regression evidence](testing/c35_idempotency.md) records six exact replays with zero incremental effects, seven cached results from eight concurrent deliveries, successful failure recovery, and one sanitized conflict audit for two identical rejected payloads. Eight targeted tests and all 128 automated tests passed. This is a single-process mock result.

## C27 opt-out verification
[Isolated consent tests](testing/c27_opt_out.md) passed in both source directions, including queued and in-flight work, replay, independent identities and manual help. The final suite passed 149 tests including 14 targeted cases. These checks used no real delivery or live provider.

## C28 human handover and status transitions

The original Instagram C28 from sample28 entered NEW, QUALIFYING, SCORED and HANDED_OVER on isolated lead 1. One review, one receipt and one event audit remained after replay, with zero outreach. Representative and phone requests also routed to review.

Each of three separate website setups had one follow-up linked to one pending, queued or processing outbox item. Instagram handover changed SCORED to HANDED_OVER and left zero actionable items with one suppressed row and one historical follow-up. A stale worker and a deliberately requeued item both failed dispatch. Later website buying intent retained review without consultation.

Operator handover from FOLLOW_UP_SENT succeeded. The original review ID and reason survived C28 until CLOSED resolved it. FOLLOW_UP_SENT to SCORED, repeated HANDED_OVER and CLOSED to HANDED_OVER each returned 409 with identical lead snapshots and three rejection audits plus three timeline entries. Both combined stop and assistance variants kept one manual review, OPTED_OUT and zero messages despite later buying interest.

Mock SQLite results in test_c28.py were 9 passed and 0 failed. The full suite including those tests passed 158 with 0 failures in 19.53 seconds.

## C29 sensitive language

[Original fixture validation](testing/c29.md) matched all five labelled fields, COLD, review, silent handling and both first-event identity flags. Observed score was 0/100 with 40% extraction and decision confidence. Replay and prior opt-out passed. Two targeted tests and all 160 suite tests passed with zero failures.
