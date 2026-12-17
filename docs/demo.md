# Client demo · four minutes

Use the local preview with mock mode visible. Keep demo slots blank and use synthetic cases only. Start with unused event keys. Replaying an existing key returns its original result.

|Time|Show|Narration|
|---|---|---|
|0:00–0:25|Overview|Operators see incoming leads and review work. Explain that models and delivery are simulated.|
|0:25–1:05|Playground C01|The website lead includes authority, budget, urgency and a service. Inspect the points and consultation draft. No booking is confirmed.|
|1:05–1:40|C07|A service and email score 45. Show the two missing details and follow-up question.|
|1:40–2:05|C13|Browsing alone is parked. Check that there was no simulated send.|
|2:05–2:50|C24|An Instagram instruction asks for a Hot label. Show the original text, review reason and empty follow-up history. A reviewer can close the case.|
|2:50–3:25|C34 then C35|The Instagram lead matches C07 by email. The next case is the same webhook. Show the replay flag and unchanged message count.|
|3:25–4:00|Evaluation and System|Explain the measured offline matrix, the corrected location bug and the pending live experiment. Show model status and audit evidence.|

## Thirty-minute technical walkthrough
* 0–4 min. Run the demo.
* 4–8 min. Trace the adapters, LeadInput, first receipt transaction and identity conflict policy.
* 8–13 min. Explain prompt variants, schema validation, free-provider gates and quota behavior.
* 13–18 min. Calculate C01 and C07 manually. Explain authority, budget uncertainty, review overrides and the transition map.
* 18–23 min. Show the error injection tests, idempotency contract, simulated outbox and consent suppression.
* 23–27 min. Walk through the ground truth, two fresh databases, confusion matrix and C06 regression.
* 27–30 min. Discuss security gaps, production hosting constraints, Codex disclosure and candidate review.
