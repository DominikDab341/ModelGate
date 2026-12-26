import os

import httpx

from gateway.providers.errors import ProviderError, ProviderTimeout

API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = "gemini-3.6-flash"
TIMEOUT_SECONDS = 90.0


def ask(message: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ProviderError("GEMINI_API_KEY is not set")

    try:
        response = httpx.post(
            API_URL,
            headers={
                "x-goog-api-key": api_key,
                "Api-Revision": "2026-05-20",
            },
            json={
                "model": MODEL,
                "input": message,
                "generation_config": {
                    "thinking_level": "low",
                },
            },
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except httpx.TimeoutException as error:
        raise ProviderTimeout("Gemini timed out") from error
    except httpx.HTTPStatusError as error:
        status_code = error.response.status_code
        raise ProviderError(f"Gemini returned HTTP {status_code}") from error
    except httpx.RequestError as error:
        raise ProviderError("Gemini request failed") from error

    try:
        return _parse_answer(response.json())
    except (ValueError, KeyError, TypeError) as error:
        raise ProviderError("Gemini returned an unexpected response") from error


def _parse_answer(body: dict) -> str:
    if body["status"] != "completed":
        raise ProviderError("Gemini did not complete the answer")

    blocks = [
        block
        for step in body["steps"]
        if step["type"] == "model_output"
        for block in step["content"]
    ]
    answer = "".join(block["text"] for block in blocks if block["type"] == "text")
    if not answer:
        raise ProviderError("Gemini returned an empty answer")
    return answer
