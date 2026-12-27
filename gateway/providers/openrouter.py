import os

from gateway.providers import http
from gateway.providers.errors import ProviderError
from gateway.schemas import ChatResponse, Usage

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-lightning:free"
TIMEOUT_SECONDS = 90.0


def ask(message: str) -> ChatResponse:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise ProviderError("OPENROUTER_API_KEY is not set")

    response = http.post(
        "OpenRouter",
        API_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        payload={
            "model": MODEL,
            "messages": [{"role": "user", "content": message}],
            "reasoning": {"effort": "none"},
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
    except (ValueError, KeyError, TypeError, IndexError) as error:
        raise ProviderError("OpenRouter returned an unexpected response") from error


def _parse_answer(body: dict) -> str:
    choice = body["choices"][0]
    if choice["finish_reason"] != "stop":
        raise ProviderError("OpenRouter did not complete the answer")

    answer = choice["message"]["content"]
    if not answer:
        raise ProviderError("OpenRouter returned an empty answer")
    return answer


def _parse_usage(body: dict) -> Usage:
    usage = body["usage"]
    return Usage(
        input_tokens=usage["prompt_tokens"],
        output_tokens=usage["completion_tokens"],
    )
