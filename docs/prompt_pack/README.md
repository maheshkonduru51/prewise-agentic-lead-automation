# Qualification contracts

v1 is a concise extraction baseline. v2 distinguishes industry from service, requires literal evidence and makes ambiguity explicit. Both receive a separate customer data message. The JSON schema comes from Qualification.model_json_schema() in domain.py. Groq receives the schema in the system instruction. Gemini and Ollama receive native schema options.

Only the selected provider runs during a comparison. Each pass starts with a clean SQLite database and the same case order. Temperature is zero. A malformed response can trigger one repair attempt. Policy flags bypass inference in either pass. Mock mode never executes the prompts.

String checks reject facts absent from the input. They cannot prove that a present phrase has the right meaning. Deterministic code recalculates contacts, missing fields, questions, points and routing. Escalate uncertain facts for human review. Never use this fixture as evidence of live model quality.

## Qualification V3
[Prompt](../../prompts/qualification/v3.md) · [Shared schema](schema_v3.json) · [Regression evidence](../testing/v3/README.md)

V3 responds to the Groq C01 authority omission, merged service and time, and overconfidence. It is the default for new events and qualification retries. V1 and V2 remain available by version. Replaying an existing receipt returns the stored version. Use a fresh synthetic event ID to see V3.

The model supplies need, verbatim budget, currency, timeline, authority and exact evidence. The backend verifies spans against the original enquiry and checks supported self-identification patterns. Unsupported or inconsistent evidence clears the affected fact and lowers confidence. The operator profile retains the original need, budget string and authority fields. The additional extraction object exposes requirement, numeric budget and tri-state decision_maker. The original event remains separate. Negative authority has no role points. Missing authority is null.

Field confidence is a rule-adjusted estimate. Supported fields are capped at 0.95 and model confidence. Missing values have null confidence. A budget missing currency is capped at 0.70 and the recognized typo websit at 0.75. Overall confidence takes the minimum of input confidence, mean supported field confidence when available, and 0.95 minus 0.05 per missing core fact. Conflicts, invalid evidence and detected injection cap the estimate at 0.40. No probability calibration is claimed. The commercial rubric is unchanged.

Known limits include narrow multilingual role patterns, simple currency parsing, ambiguous ranges and the inability of substring checks alone to prove semantics. Roles such as founder are an assignment heuristic for authority. Explicit denial or manager approval overrides that heuristic. Compare prompts offline with python -m scripts.compare_v3. This calls the existing trial harness on separate in-memory databases with network connections blocked. Only a separately approved hosted trial can measure prompt quality.

## V3.1 candidate
[Prompt](../../prompts/qualification/v3_1.md) · [Offline comparison](../testing/v3_1/comparison.md)

Use version v3_1 explicitly. V3 remains the default. The candidate shares V3 grounding, scoring, routing and the Pydantic model. For parsed model responses, providers.py captures raw_confidence before grounding and adjusted_confidence afterward in the model metadata retained with the event and audit. Mock values are synthetic. The confidence formula above is unchanged. Use python -m scripts.compare_v3_1 for the isolated comparison. These scripts refresh their respective comparison files under docs/testing. Run in a clean working tree and inspect changes before committing.
