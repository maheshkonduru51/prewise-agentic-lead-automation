# C35 webhook idempotency · 18 December 2026

Synthetic fixtures, mock qualification and temporary SQLite only. C35 is the label for a byte-equivalent JSON object after parsing, with the same sender, message and event ID as C34. The stored key is instagram:C34. Identity matching and delivery replay are separate flags. Each test starts in a fresh database. IDs below are local to that test.

|Scenario|Observed outcome|
|---|---|
|Seed website:C07, then instagram:C34|Receipt IDs 1 and 2 both resolved to lead 1, Demo 7. C34 was a distinct event for an existing customer.|
|C35 first replay plus five more|Six cached responses identical to C34 except replay=true. Two total processing calls and two simulations including C07. Before and after totals were 1 lead, 2 receipts, 2 qualifications, 2 follow-ups, 2 outbox rows, 2 decision audits, 0 reviews and 8 activities.|
|Changed message with C34 ID twice|Two HTTP 409 rejections. Original decision preserved. One extra conflict audit linked to receipt 2, with SHA-256 digest and no rejected message. Identical rejected payloads do not multiply that audit.|
|C34 and C34-distinct, same customer|Lead 1, receipts 1 and 2, two processing calls, two follow-ups, two outbox rows and two decision audits.|
|Injected crash during scoring|One pending receipt survived. Provisional profile and activity rolled back. Retry reused receipt 1, creating one lead, qualification, follow-up, outbox and audit. Two processing attempts, one simulation. Another replay returned the cached result.|
|Eight concurrent C34 deliveries|One processing call, seven replays, lead 1 and receipt 1. One simulation, follow-up, outbox, qualification and audit.|
|Opt-out and human handover|Replaying the original event and the hold event left the current OPTED_OUT or HANDED_OVER state unchanged. No additional simulation or record.|
|Conflicting phone on same email|Lead 1 stayed separate from review record's lead 2. Replay preserved exactly one review, two receipts and one original outbox row.|

Replay responses describe the historical event. Consult the current lead for present consent. The conflict audit deduplicates normalized payloads per receipt. Processing compares validated payloads, not raw transport bytes. The concurrency test exercises eight threads under the existing single-worker lock. It does not establish multi-process guarantees or exactly-once external delivery.

Eight targeted tests passed. The first full run blocked Windows asyncio socket-pair setup, causing 25 setup errors. Allowing only Python's internal loopback socketpair while blocking other IP connections yielded 128 passed. No live API, production writes or customer communication.
