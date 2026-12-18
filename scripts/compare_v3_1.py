"""Isolated mock-only comparison. No vendor tokenizers or remote storage."""

from scripts.compare_v3 import compare
from pathlib import Path
import json
from unittest.mock import patch
from backend.providers import prompt_text, groq_system
from backend.domain import normalize, Website


def sizes():
    x = normalize(
        Website(**json.loads(Path("cases.json").read_text(encoding="utf8"))[0]["raw"])
    )
    data = x.model_dump_json()
    result = {}
    for version in ("v3", "v3_1"):
        prompt = prompt_text(version)
        system = groq_system(prompt)
        result[version] = dict(
            prompt_chars=len(prompt),
            words=len(prompt.split()),
            schema_chars=len(system) - len(prompt),
            input_chars=len(system) + len(data),
        )
    for r in result.values():
        r["estimated_prompt_tokens"] = round(r["prompt_chars"] / 4)
        r["estimated_input_tokens"] = round(
            1540 * r["input_chars"] / result["v3"]["input_chars"]
        )
    return result


if __name__ == "__main__":
    with patch("socket.socket.connect", side_effect=AssertionError("offline only")):
        out = Path("docs/testing/v3_1")
        compare(("v3", "v3_1"), out)
        (out / "sizes.json").write_text(json.dumps(sizes(), indent=2), encoding="utf8")
        print(sizes())
