# C27 · Cross-source consent enforcement

## Offline evidence

Each scenario used a fresh temporary SQLite database with mock qualification and blocked network access. The original website:C27 fixture contains Unsubscribe and demo27@example.com. The inverse case uses a synthetic Instagram unsubscribe for that same normalized contact. IDs are isolated test IDs.

|Scenario|Observed result|
|---|---|
|Website first|website:C27, instagram:ig-buy, website:warm and crm:crm-buy linked to lead 1. Four receipts and four audits. No follow-ups or outbox messages.|
|Instagram first|instagram:ig-stop, website:buy, website:warm and crm:crm-buy linked to lead 1. All suppressed.|
|Never-dispatched queue|One queued follow-up before unsubscribe, zero actionable afterward. The retained outbox row was suppressed. A later dispatch attempt returned false without invoking transport.|
|Pending, queued, processing, scheduled and failed work|Each started with one outstanding row. Each ended with zero actionable rows, one retained history row and a suppressed retry error. A worker holding an old snapshot could not dispatch.|
|Consultations|A simulated scheduled booking and an outstanding demo preference were suppressed. Earlier simulated delivery history remained intact. No live calendar was involved.|
|Replay|Four replays each of the stop and the original enquiry left two receipts, two audits, one historical simulated message and one consent transition.|
|Independent contact|A different sender and email resolved to lead 2 and remained eligible for one simulated follow-up.|
|Buying intent and support|Hot and Warm enquiries and informal re-consent did not restore eligibility. A human request created a manual review with marketing still disabled.|
|In-flight race|A second thread registered an opt-out while the first paused between enqueue and dispatch. Zero transport calls, one suppressed outbox row, two audits.|
|Phone match|A formatted website phone matched the Instagram digits following USD 2500. An injected late queue item was blocked independently of cancellation.|

An extra regression exposed concatenation of budget digits with the following phone. The contact parser now excludes marked amounts before phone matching. The same fixture passed after correction. Final totals were 14 targeted tests and 149 full-suite tests, zero failures. See [security controls](../security.md).
