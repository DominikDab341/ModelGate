import os

import httpx

API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = "gemini-3.6-flash"


def ask(message: str) -> str:
    response = httpx.post(
        API_URL,
        headers={
            "x-goog-api-key": os.environ["GEMINI_API_KEY"],
            "Api-Revision": "2026-05-20",
        },
        json={
            "model": MODEL,
            "input": message,
            "generation_config": {
                "max_output_tokens": 1024,
                "thinking_level": "low",
            },
        },
        # TODO: restore a timeout and return 504 when it is exceeded.
        timeout=None,
    )
    response.raise_for_status()
    # TODO: handle status "incomplete": the token limit includes thinking,
    # so the answer may be cut off or empty.
    steps = response.json()["steps"]
    blocks = [
        block
        for step in steps
        if step["type"] == "model_output"
        for block in step["content"]
    ]
    return "".join(block["text"] for block in blocks if block["type"] == "text")
