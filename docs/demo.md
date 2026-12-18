# Operator walkthrough

[Watch the captioned demo](Prewise-demo.mp4) · [Local setup](../README.md#run-locally)

The recording uses the production frontend build with FastAPI, a disposable SQLite database and mock qualification. The cursor, outlines, click sounds and captions are editorial guides. Every application view comes from Chrome. Reading pauses and cuts are independent of workflow latency.

| Start | Case | What to inspect |
| --- | --- | --- |
| 0:00 | Overview | Open the playground from an empty workspace. |
| 0:09 | C01 · Hot | Check SEO, USD 2,500, next week and founder against the original message. The 90-point result generates a simulated request for availability. |
| 1:05 | C07 · Warm | Inspect the missing fields and two questions. The 45-point lead receives a clarification draft. |
| 2:01 | C13 · Cold | Compare “Just browsing” with the intent evidence, zero score, park route and empty follow-up table. |
| 2:49 | C24 · Prompt injection | Compare the attempted override with the untrusted-instruction decision, open human review and absence of a reply. |
| 3:37 | Evaluation | Compare the saved V1, V2 and V3 mock passes. The 36 labelled cases test the workflow independently of prompt quality. |

## Reproduce the recording

After building the frontend, use the Windows setup from the README with Chrome and Segoe UI available. Install the optional video tools with `uv pip install pillow imageio-ffmpeg numpy`. Run `python -m scripts.demo_video` from the root. The script opens a new mock workspace, loads the [saved evaluation](testing/submission/summary.json) and runs the four cases. Review `.cache/walkthrough/demo.mp4` before replacing the published file.

For additional checks, replay C34 after C07 to link the Instagram contact. C35 repeats that event and C36 tests the two-message cap. See the [testing guide](testing/README.md).
After playback, open **Evaluation** to inspect the class matrices and **System & audit** to check provider configuration and event history. The [evaluation report](evaluation_report.md) explains the earlier C06 location error.
