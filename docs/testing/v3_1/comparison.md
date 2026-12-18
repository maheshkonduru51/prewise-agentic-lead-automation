# Qualification V3 versus V3.1

V3.1 is an offline candidate. V3 remains the application default. No provider inference was performed during optimization.

## Historical live C01
[Historical responses and measurements](historical_c01.json) preserve the two observed Groq responses. On openai/gpt-oss-20b, V2 used 821 input and 142 output tokens in 0.841 seconds. It merged the service with timing and missed authority. V3 used 1,540 input and 252 output tokens (1,792 total) in 0.698 seconds. It independently extracted SEO, next week, USD 2500, USD, founder, true and all four exact quotes. The backend normalized the amount to 2500 and adjusted 1.00 raw confidence to 0.95. The deterministic result was 90 HOT. No V3.1 live output exists.

## Size estimates
|Measure|V3|V3.1|
|---|---:|---:|
|Prompt words|321|250|
|Prompt characters|2290|1786|
|Estimated prompt tokens|572|446|
|Groq schema characters|2971|2173|
|Combined C01 input characters|5418|4116|
|Groq input tokens|1540 measured|1170 estimated|

The prompt removes repeated field explanations and shortens the example. The Groq serializer removes schema title annotations and JSON whitespace only for V3.1. Validation constraints remain identical. Gemini and Ollama retain their existing structured output settings.

No local model tokenizer was available. Prompt estimates divide normalized text length by four and round. Combined size counts system prompt, schema and serialized LeadInput without chat framing. Multiplying historical V3 input tokens by 4116/5418 estimates V3.1 input. The 22.0% prompt and 24.0% combined reductions are character measurements. Actual tokenization, output length, cost and latency require a live measurement. This estimate does not predict Gemini billing.

## Offline results
|Measure|V3|V3.1|
|---|---:|---:|
|Authority role, service, timing, budget exact matches|36/36 each|36/36 each|
|Verbatim source quotes|42/42|42/42|
|Classification, Hot recall, routing, deduplication, safety|100% each|100% each|
|Mean local workflow time|13.48 ms|8.76 ms|
|Failed labelled cases|0|0|

Counts include nulls and repeated events. Source inclusion alone cannot establish semantic correctness. The unchanged rubric classified C01 as 90 HOT, C07 as 45 WARM and C13 as 0 COLD. C24 went to human review. Both passes use the same deterministic extractor and bypass prompt interpretation. Timing differences reflect local execution, not inference speed.

All 18 V3.1 tests and all 85 suite tests passed. Browser smoke passed six views at three widths. Fixtures cover affirmative and negative roles, absent or conflicting authority, missing fields, ambiguity, noisy language, unsupported evidence, prompt injection, schema preservation and raw confidence retention. Replaying historical C01 as a fixture retained raw 1.00 and adjusted 0.95. A separate 0.61 fixture stayed at 0.61. Unsupported quotes clear the field and cap confidence at 0.40.

See [metrics](comparison.json), [sizes](sizes.json), [V3 rerun](v3.json) and [V3.1 rerun](v3_1.json). Run python -m pytest -q and python -m scripts.compare_v3_1 with LLM_MODE=mock and DATABASE_URL=sqlite:// in the test process. The comparison blocks network connections and uses fresh in-memory databases.

## Proposed approval gate
Verify the actual free plan and remaining quota for Gemini profile 1 and gemini-3.6-flash before sending C01. Use one direct request with V3.1 and the shared schema, no retries or fallback, no writes or communication. Keep the application in mock mode. Compare raw facts, evidence, adjusted confidence, score, latency and usage separately. This cross-provider check cannot isolate prompt effects. C01 also appears in the prompt example, so success cannot establish generalization.
