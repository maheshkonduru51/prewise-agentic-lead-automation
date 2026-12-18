# Prewise provider and database readiness

This record covers checks on 17 December 2026. See the [current report](FINAL_COMPLETION_REPORT.md) for subsequent Groq observations and database verification.

## Private configuration

The backend loaded the expected settings from %LOCALAPPDATA%\Prewise\providers.env. All expected private fields were present and matched the process settings. Groq, three Gemini credentials, the project URL, session pooler URI and CRM token were populated. The check emitted presence flags only. FREE_ONLY_MODE is true, ALLOW_PAID_API_USAGE is false and the hosted approval list is empty. Ollama is enabled. No credential is included here.

## Supabase PostgreSQL — verified

The connector showed the active project prewise-lead-automation under the organization Prewise-lead-automation. The project identifier matched both private connection settings. The session pooler reached database postgres, schema public, over TLS on port 5432. The supplied URI did not explicitly require TLS, so db.py now requires it for Supabase pooler connections while retaining stronger certificate verification modes.

The initial public schema contained zero tables. Reviewed database/schema/postgres.sql and applied the corresponding Alembic upgrade through revision 9a21bc913a71. No table was dropped, reset or truncated.

|Area|Verified tables|
|---|---|
|Identity and intake|leads, events, lead_activities|
|Qualification and decisions|qualifications, audit_logs, human_reviews|
|Actions and recovery|follow_ups, message_outbox, processing_errors|
|Operations|evaluation_results, integration_connections|

All eleven application tables plus alembic_version were present. SQLAlchemy metadata comparison found no differences. PostgreSQL reported 12 primary keys, 10 foreign keys, 6 unique constraints and 38 valid indexes with zero invalid indexes.

RLS was enabled on all 12 tables. There were zero public-schema policies. Neither anon nor authenticated had SELECT, INSERT, UPDATE or DELETE privileges on those tables. The connector independently confirmed the RLS and grants result. The privileged backend can write through the session pooler. Keep this credential server-side. This does not provide authentication for the local HTTP API.

The SQL insert, read and rollback check passed. The application separately stored a synthetic website lead, retrieved its WARM decision, simulated follow-up and one audit record, and recognized the repeated event. The enclosing transaction rolled back. Zero test leads remained under the test ID. No outbound message was sent.

The local preview deliberately uses SQLite. To use the configured PostgreSQL connection in mock mode, start .\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000 --no-access-log from the project root and use the Vite development frontend. The preview on port 8010 remains isolated.

## Hosted configuration at the time of inspection

|Provider|Configured model|Readiness|
|---|---|---|
|Groq|openai/gpt-oss-20b|Key present. No hosted request made.|
|Gemini profiles 1, 2 and 3|gemini-3.6-flash|All keys present. Profile 1 selected. No rotation or hosted test.|
|Optional Gemini candidate|gemini-3.5-flash-lite|Documented model. Requires separate eligibility confirmation before selection.|

[Groq limits](https://console.groq.com/docs/rate-limits) list 10 requests per minute, 100 per day, 8,000 tokens per minute and 200,000 per day for this model on the published free plan. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) lists both configured Gemini identifiers with standard free-tier access. Published availability does not prove account eligibility, valid keys or remaining quota. Verify the exact account in [Groq Console](https://console.groq.com/settings/limits) and [Google AI Studio](https://aistudio.google.com/rate-limit). No paid service was activated.

## Local inference — verified

Ollama 0.40.23 responded on localhost:11434 and listed qwen3:4b. One direct local adapter call used synthetic C01 and prompt v2. Elapsed time was 23.29 seconds with 348 combined tokens. The response passed Qualification Pydantic validation and the application's grounding checks. Service, authority, timeline and email matched the fixture. This single check does not measure dataset accuracy.

## Earlier local adapter checks

The earlier CPU run used Ollama 0.40.23 with a 4,096-token context. The reported model allocation was 3.2 GB.

The first local CLI trial was stopped manually during extended reasoning. A second returned OK with extra text. The initial local_probe.py /api/chat schema probe took 13.2 seconds and 75 generated tokens. It produced valid JSON but missed the need and put the email under authority. The application now rejects that misplacement. A first prompt revision returned incomplete fields at confidence zero. The final Ollama adapter requires explicit nullable fields and describes their meaning. A direct C01 adapter test returned Mira Shah, the correct synthetic email, SEO, 2500, USD, next week, founder and confidence 0.95 in 16.13 seconds with 348 total tokens. It passed the application validator. The amount and currency were separate, so strict string matching against USD 2500 would differ. This was a local adapter check only, not a full live evaluation or a general accuracy estimate.
