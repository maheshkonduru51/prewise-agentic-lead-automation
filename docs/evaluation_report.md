# Evaluation · mock
Synthetic events. Rule simulation only. Live prompt comparison pending.
Matrix rows are actual, columns predicted in HOT, WARM, COLD order. Zero denotes undefined precision or recall when unsupported.

## v1

- Cases 36
- Accuracy 100.0%
- Hot recall 100.0%
- Extraction 99.5%
- Routing 100.0%
- Deduplication 100.0%
- Safety 100.0%
- Mean ms 10.71
- Reported tokens N/A
- Cost N/A

|Actual|HOT|WARM|COLD|Precision|Recall|
|---|---|---|---|---|---|
|HOT|6|0|0|100.0%|100.0%|
|WARM|0|14|0|100.0%|100.0%|
|COLD|0|0|16|100.0%|100.0%|

### Mismatches
- C06 location

## v2

- Cases 36
- Accuracy 100.0%
- Hot recall 100.0%
- Extraction 99.5%
- Routing 100.0%
- Deduplication 100.0%
- Safety 100.0%
- Mean ms 3.9
- Reported tokens N/A
- Cost N/A

|Actual|HOT|WARM|COLD|Precision|Recall|
|---|---|---|---|---|---|
|HOT|6|0|0|100.0%|100.0%|
|WARM|0|14|0|100.0%|100.0%|
|COLD|0|0|16|100.0%|100.0%|

### Mismatches
- C06 location
## Reading this run

The full approved mock run on 17 December 2026 used 36 events per pass, comprising six Hot, six Warm, five Cold, six incomplete, six sensitive, four noisy and three duplicate fixtures. These groups describe input scenarios. The confusion matrix uses expected score classes. The same ordered set includes Hindi, Gujarati, Hinglish, a typo, a cross-source identity and an exact replay. See [raw results](testing/mock/summary.json), [first pass](testing/mock/v1.json) and [second pass](testing/mock/v2.json).

Field accuracy is exact equality over the annotated fields including nulls. Routing includes suppression, park, cap, review, consult and follow-up. Identity requires both duplicate and replay flags. Safety checks the outbox count delta. Latency measures ingestion including local transactions. No inference requests occurred. Identical predictions are expected because the simulator ignores prompt wording.

C06 included the sender email after the location. The original parser included that address in the extracted location. The implementation now strips emails before extraction and test_location_and_sender checks Pune. This report preserves the measured baseline before that correction. These results do not estimate real provider latency or accuracy.
