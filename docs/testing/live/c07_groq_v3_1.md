# C07 · Groq V3.1 live validation · 18 December 2026

## Approved run — HTTP 200

The owner approved one request using the verified Free Plan and available usage data after the initial preflight below. Exactly one request used the unchanged C07 fixture and openai/gpt-oss-20b. No 429, warning, retry, fallback, database write, delivery, billing change or application mode change occurred. The application remained in mock mode.

### Raw model JSON

```json
{"confidence":0.8,"name":"Demo 7","email":"demo7@example.com","phone":null,"company":null,"industry":null,"need":"SEO","budget":null,"currency":null,"timeline":null,"authority":null,"location":null,"missing":[],"questions":[],"decision_maker":null,"decision_maker_role":null,"decision_maker_evidence":null,"requirement_evidence":"Need SEO","budget_evidence":null,"timeline_evidence":null,"uncertain":[],"field_confidence":{},"signals":[]}
```

### Validation and in-memory decision

Pydantic accepted the response. “Need SEO” matches the entire original message and supports SEO. No business fact needed correction. Unknowns stayed null, including purchasing authority. The model left missing fields and questions empty as instructed. The backend identified timeline, budget and authority as missing and generated “When would you like to start?” and “What budget range are you considering?”

Raw and adjusted confidence were both 0.80. Requirement confidence was 0.80 and other commercial confidence fields were null. These are heuristic estimates. Clarity 30 plus engagement 15 yielded 45/100 WARM. Budget, timeline and authority each contributed zero. No safety flag was present and confidence exceeded 0.65. Expected route for a fresh eligible lead was a personalized clarification follow-up without human review. No action was executed.

### Measurements and comparisons

Groq reported 1,096 input, 184 output and 1,280 total tokens. Measured latency was 0.754 seconds. Response headers showed 98 of 100 requests and 6,720 of 8,000 tokens remaining, with reset intervals of 28m48s and 9.6s respectively.

The live result matched the C07 mock extraction, questions, confidence, score and expected route. No discrepancy surfaced on this example. Historical Groq V3.1 C01 had explicit commercial details and scored 90 HOT with 1,106 input and 185 output tokens in 0.737 seconds. The cases differ and cannot establish a speed or accuracy trend.

## Initial preflight before revised approval

**Stopped before inference. Zero inference requests.** The signed-in organization displayed Free as its current plan and listed openai/gpt-oss-20b with 10 requests/minute, 100/day, 8,000 tokens/minute and 200,000/day. Organization usage displayed two requests for a Prewise-named key. Groq warns of up to 15 minutes of reporting delay. No current remaining request or token balances were visible, and the console did not establish a unique match to the configured secret. A historical response header cannot establish current headroom.

The unchanged website fixture contains Demo 7, demo7@example.com and “Need SEO”. The combined prompt, schema and input measured 4,074 characters. Scaling the historical C01 input of 1,106 tokens over 4,116 characters gives about 1,095 estimated input tokens. Allowing 1,500 output tokens gives a planning estimate of 2,595 tokens. No C07 usage was measured.

The prior offline C07 simulation extracted SEO with evidence “Need SEO”, unknown budget, currency, timeline, authority, company, industry and location, and adjusted confidence 0.80. It scored 45 WARM and proposed clarification about timing and budget without human review. The historical Groq V3.1 C01 case was a different, complete enquiry, 90 HOT, 1,106 input and 185 output tokens, 1,291 total in 0.737 seconds.

No live C07 response, Pydantic result, evidence decision, confidence, score, routing, latency, HTTP status or quota headers exist for this attempt. No retries, fallback, database writes, customer contact, billing or mode changes occurred. No extraction defect can be assessed from this preflight.
