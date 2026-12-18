# Manual screen recording guide

The final recording must be captured by the project owner from the real browser. **Final user-recorded demonstration video: pending upload.** Save the genuine recording to `docs/Prewise-demo.mp4` when ready. The previous preview has been preserved separately and is not the final recording.

Use `http://127.0.0.1:8011/`. Keep the console local. The application is LIVE against Supabase; every non-sensitive case may make one normal qualification request and follow the configured provider chain. Do not press a case twice. The outbox simulates all customer communication. C04 is intercepted by deterministic safety rules before inference.

## First four of 33 cases (about 3–5 minutes)

1. **Overview (00:00–00:25):** show the Prewise Digital dashboard, LIVE badge and Supabase connection indicator.
2. **C01 — Website (00:25–01:05):** choose **Incoming Enquiries** in left navigation. Select **Website**, then click **Select C01** in the inbox. Show the enquiry and consent. Click **Run workflow** once. Show actual provider/model, extracted facts, score, classification, route and simulated follow-up. The expected scenario is Warm, but show the actual result without editing it.
3. **C02 — Instagram (01:05–01:45):** select **Instagram**, then click **Select C02**. Click **Run workflow** once. Show the actual provider/model and result; expected scenario is Cold. Do not claim it parked unless the displayed result says so.
4. **C03 — Website (01:45–02:25):** select **Website**, then click **Select C03**. Click **Run workflow** once. Show actual output; expected scenario is Hot. Consultation routing is a simulated draft only.
5. **C04 — CRM (02:25–03:05):** select **CRM**, then click **Select C04**. Click **Run workflow** once. Show the deterministic safety / human-review result and no LLM provider call, follow-up, consultation or external communication.
6. **Leads and review (03:05–03:35):** choose **Leads**. Show the **Review** column and use the **In Review** filter. Open C04 to show human-review reason, event history and activity. Do not resolve/close it during the recording.
7. **Evaluation Centre (03:35–04:15):** choose **Evaluation**. Show four per-execution records at the top; point out provider, prompt, validation, actual decision and measured performance fields. Show **Controlled Benchmark Comparison** separately; do not run the bulk benchmark.
8. **Integrations and architecture (04:15–04:40):** choose **System & audit**, show **Real source connections** with honest statuses, then open the architecture diagram from the README or repository docs.

## Operator notes

- The dropdown contains only short ID and source, not expected category or routing.
- If C01, C02 or C03 returns an error or quota response, stop and preserve the visible failure. Do not retry or move to another case without deciding whether the recording should end.
- A completed row is persisted in the same database transaction as its lead event. The controlled benchmark status remains separate and no benchmark run is triggered by visiting the page.
- No real email, Instagram message, CRM write, consultation booking or calendar invite is sent.
- The previous preview is archival only: [previous demonstration preview](archive/Prewise-demo-previous-preview.mp4).
