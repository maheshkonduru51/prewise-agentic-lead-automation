"""Explicit one-shot local benchmark. No hosted credentials or fallback."""

import json, time
from pathlib import Path
from urllib.request import Request, urlopen
from backend.domain import Qualification


def benchmark():
    body = dict(
        model="qwen3:4b",
        stream=False,
        think=False,
        format=Qualification.model_json_schema(),
        messages=[
            dict(role="system", content=Path("docs/prompt_pack/v2.txt").read_text()),
            dict(
                role="user",
                content="Name: Mira Shah; I am founder, need SEO next week. Budget USD 2500. mira@example.com",
            ),
        ],
        options=dict(num_ctx=4096, temperature=0, num_predict=512),
    )
    start = time.perf_counter()
    with urlopen(
        Request(
            "http://localhost:11434/api/chat",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        ),
        timeout=300,
    ) as response:
        result = json.load(response)
    q = Qualification.model_validate_json(result["message"]["content"])
    print(
        json.dumps(
            dict(
                seconds=round(time.perf_counter() - start, 2),
                tokens=result.get("eval_count"),
                validated=True,
                output=q.model_dump(),
            )
        )
    )


if __name__ == "__main__":
    benchmark()
