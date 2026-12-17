# Qualification contracts

v1 is a concise extraction baseline. v2 distinguishes industry from service, requires literal evidence and makes ambiguity explicit. Both receive a separate customer data message. The JSON schema comes from Qualification.model_json_schema() in domain.py. Groq receives the schema in the system instruction. Gemini and Ollama receive native schema options.

Only the selected provider runs during a comparison. Each pass starts with a clean SQLite database and the same case order. Temperature is zero. A malformed response can trigger one repair attempt. Policy flags bypass inference in either pass. Mock mode never executes the prompts.

String checks reject facts absent from the input. They cannot prove that a present phrase has the right meaning. Deterministic code recalculates contacts, missing fields, questions, points and routing. Escalate uncertain facts for human review. Never use this fixture as evidence of live model quality.
