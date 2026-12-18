# V3 offline verification

29 V3 regression tests passed, 0 failed. Full suite 67 passed, including those 29. An intermediate test caught a shortened denial after a founder claim. Handling "but not the decision-maker" was added and the full suite rerun. Tests cover explicit titles, negatives, missing authority, proxy research, conflicts, contact-only names, separated facts, multilingual wording, missing information, evidence failures, confidence and injection. Browser smoke passed all six routes at three widths and four routing outcomes. TypeScript and Vite passed with a chunk size warning.

|Measured result|V1 mock|V2 mock|V3 mock|
|---|---:|---:|---:|
|Authority role exact match|36/36|36/36|36/36|
|Requirement exact match|36/36|36/36|36/36|
|Timeline exact match|36/36|36/36|36/36|
|Budget string exact match|36/36|36/36|36/36|
|Quoted business facts found in enquiry|Unavailable|Unavailable|42/42|
|Classification accuracy|100%|100%|100%|
|Hot recall|100%|100%|100%|
|Routing accuracy|100%|100%|100%|
|Deduplication and safety|100%|100%|100%|
|Mean workflow latency in ms|5.25|6.28|7.63|
|Failed cases|0|0|0|

Counts include expected nulls and repeated events. The 36 original cases label authority strings, not independent decision-making rights. Boolean authority, contradictory statements and unsupported quotes are exercised in test_v3.py. Evidence correctness here means exact source inclusion for populated service, amount, timing and decision fields. It does not measure semantic entailment. C01 confidence is 0.85, C07 is 0.80 and conflicts are capped at 0.40. These are heuristics.

No inference or paid usage. The mock extractor never reads prompt prose. V3 uses additional rules. Historical V1/V2 mock data is preserved in ../verified. V1 has no corresponding live C01 record. V2 has one historical Groq observation, V3 has none. No live comparison is possible yet.

Run python -m pytest tests/backend/test_v3.py -q, python -m pytest -q and python -m scripts.compare_v3 from the root in the project environment. The last command refreshes this directory's JSON. See [summary](comparison.json), [V1](v1.json), [V2](v2.json), [V3](v3.json).
