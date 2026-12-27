import os

from gateway.providers import http
from gateway.providers.errors import ProviderError
from gateway.schemas import ChatResponse, Usage

API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = "gemini-3.6-flash"
TIMEOUT_SECONDS = 90.0


def ask(message: str) -> ChatResponse:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ProviderError("GEMINI_API_KEY is not set")

    response = http.post(
        "Gemini",
        API_URL,
        headers={
            "x-goog-api-key": api_key,
            "Api-Revision": "2026-05-20",
        },
        payload={
            "model": MODEL,
            "input": message,
            "generation_config": {
                "thinking_level": "low",
            },
        },
        timeout=TIMEOUT_SECONDS,
    )

    try:
        body = response.json()
        return ChatResponse(
            model=MODEL,
            answer=_parse_answer(body),
            usage=_parse_usage(body),
        )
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


def _parse_usage(body: dict) -> Usage:
    usage = body["usage"]
    return Usage(
        input_tokens=usage["total_input_tokens"],
        output_tokens=usage["total_output_tokens"]
        + usage.get("total_thought_tokens", 0),
    )
