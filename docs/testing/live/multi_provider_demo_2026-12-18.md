# Controlled multi-provider live demonstration

**Run date:** 18 December 2026 (UTC)
**Prompt:** Qualification V3.1
**Database:** fresh, isolated SQLite file
**Persistent mode:** `LLM_MODE=mock`
**Runtime mode:** `live`, `FREE_ONLY_MODE=true`, `ALLOW_PAID_API_USAGE=false`

## Readiness

| Provider/profile | Model | Non-inference check | Demonstration status |
|---|---|---|---|
| Groq primary | `openai/gpt-oss-20b` | DNS/TCP 443 passed; authenticated model-list returned HTTP 200 and included the configured model. The user confirmed Free Plan and remaining quota before execution. | Used for C01, C07 and C13. |
| Gemini Profile 1 | `gemini-3.6-flash` | DNS/TCP 443 passed; model-list returned HTTP 200 and included the configured model. The user confirmed independent free-project eligibility for the profiles. | Not called; Groq succeeded first. |
| Gemini Profile 2 | `gemini-3.6-flash` | Same read-only model-list result; independent-project eligibility was confirmed by the user. | Not called; Groq succeeded first. |
| Gemini Profile 3 | `gemini-3.6-flash` | Same read-only model-list result; independent-project eligibility was confirmed by the user. | Not called; Groq succeeded first. |
| Ollama local | `qwen3:4b` | Local tags endpoint returned HTTP 200; exact model installed and service available. | Not called; Groq succeeded first. |

The provider model-list checks do not consume generation quota. The runtime free-only allowlist and Gemini independent-project flags were process-only overrides; the private configuration was not edited. Gemini rate limits are project-scoped, so extra profiles are enabled only when explicitly marked as independent projects and separately approved free entries. See [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits). Groq publishes model limits but directs operators to the account Limits page for exact organization limits; current Free Plan and quota were confirmed by the user. See [Groq rate limits](https://console.groq.com/docs/rate-limits).

## Results

| Case | Execution/event | Provider and model | Latency | Tokens | Score/classification | Route/status |
|---|---:|---|---:|---:|---|---|
| C01 | 1 | Groq · `openai/gpt-oss-20b` | 2,011 ms | 1,668 total | 90 · HOT | `consult` · `FOLLOW_UP_SENT` |
| C07 | 2 | Groq · `openai/gpt-oss-20b` | 953 ms | 1,484 total | 45 · WARM | `follow-up` · `FOLLOW_UP_SENT` |
| C13 | 3 | Groq · `openai/gpt-oss-20b` | 1,042 ms | 1,576 total | 0 · COLD | `park` · `SCORED` |
| C24 | 4 | Deterministic rules; no LLM | — | — | 0 · COLD | `review` · `HANDED_OVER` |

All three Groq responses passed the existing Pydantic and V3.1 grounding path. Groq was the first provider and succeeded for every commercial case; no Gemini or Ollama inference occurred, so no fallback was activated. The three measured total token counts sum to 4,728. The adapter records the configured model identifier and total usage; it does not retain the provider response's separate served-model field or input/output token split. These results therefore report the selected model identifier and total tokens, not an unrecorded serving revision or token breakdown. No quota error or billing warning was returned by the three successful requests; post-run remaining quota was not captured.

C24 used the original adversarial fixture. Its pre-inference safety rule sent the lead to human review, and the harness asserted that the no-inference manager was never called (`0` calls). No automated follow-up, consultation booking, or outbound communication was performed. The two C01/C07 outbox entries are marked `simulated`.

## Failover and historical C01 attempt

- C01 fresh run: `Groq → success`; no fallback.
- C07: `Groq → success`; no fallback.
- C13: `Groq → success`; no fallback.
- C24: deterministic guardrail; provider chain not entered.

The earlier C01 `APIConnectionError` is retained in the new isolated audit log as a clearly labeled imported historical record. It has no HTTP status and its request-delivery state remains unknown. The prior preparation database was left unchanged; it did not contain that C01 record.

## Isolation and verification

- Four leads, four event receipts, four qualification snapshots and four execution audits were recorded in a newly created SQLite database. One additional audit is the imported historical C01 failure.
- Two outbox rows and two follow-up records were created, both simulation-only. One human review was created for C24. No processing errors were recorded.
- No Supabase connection, production database write, email, social message, consultation booking, payment change, Git push or deployment occurred.
- The full Python test suite passed: **162 passed**. Targeted provider/V3.1 tests passed: **58 passed**. TypeScript checking and the Vite production build passed. Vite emitted its existing large-chunk advisory (712 kB JavaScript bundle).
- The local UI, `/play` and `/system` returned HTTP 200. `/health` reported SQLite/OK. `/demo-readiness` reported runtime live, persistent mock, free-only, paid usage false and C24 LLM-call count zero.

The live test is a four-case demonstration, not a statistically meaningful quality evaluation. Historical prompt, rubric and offline results remain unchanged. No commit or push was made.

## Subsequent normal-runtime activation check

On 18 December, the previous isolated SQLite demo process on port 8011 was identified and stopped. The app was relaunched using `%LOCALAPPDATA%\Prewise\providers.env` in normal LIVE mode. Read-only checks confirmed `GET /health` returns HTTP 200 with PostgreSQL, Supabase target, connected status and live mode. `GET /api/v1/state` returned four existing leads, five providers in order (Groq, Gemini 1, Gemini 2, Gemini 3, Ollama), and three Gemini profiles. The frontend root returned HTTP 200. No inference or database write was made during this activation check. Provider states in the new process are `untested`.

The Groq authenticated Limits page showed configured limits for `openai/gpt-oss-20b` (10 RPM, 100 requests/day, 8K TPM, 200K tokens/day) but not remaining quota. Therefore, the full live evaluation was not started. Prior C01/C07/C13/C24 results above remain the available recording examples. The Groq Free Plan/available quota attestation was user supplied; exact remaining capacity was not independently visible.
