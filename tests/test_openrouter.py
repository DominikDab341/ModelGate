import json

import httpx
import pytest
from fastapi.testclient import TestClient

from gateway.main import app
from gateway.providers import openrouter
from gateway.schemas import Model

COMPLETED = {
    "choices": [
        {
            "finish_reason": "stop",
            "message": {"role": "assistant", "content": "Hello there"},
        }
    ],
    "usage": {
        "prompt_tokens": 7,
        "completion_tokens": 23,
        "completion_tokens_details": {"reasoning_tokens": 20},
    },
}


@pytest.fixture
def mock_openrouter(monkeypatch):
    def install(
        response: httpx.Response | None = None,
        *,
        error: httpx.RequestError | None = None,
    ) -> list[httpx.Request]:
        requests = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            if error is not None:
                raise error
            return response

        client = httpx.Client(transport=httpx.MockTransport(handler))
        monkeypatch.setattr(httpx, "post", client.post)
        monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
        return requests

    return install


def ask(
    message: str = "Hi", model: str = Model.NEMOTRON_3_5_LIGHTNING
) -> httpx.Response:
    return TestClient(app).post(
        "/api/chat/completions", json={"model": model, "message": message}
    )


@pytest.mark.parametrize(
    "model",
    [
        Model.NEMOTRON_3_5_LIGHTNING,
        Model.NEMOTRON_3_5_SUPER_VL,
        Model.NEMOTRON_3_NANO_OMNI,
    ],
)
def test_openrouter_model_returns_unified_response(mock_openrouter, model):
    requests = mock_openrouter(httpx.Response(200, json=COMPLETED))

    response = ask(model=model)

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Hello there",
        "model": model,
        "usage": {"input_tokens": 7, "output_tokens": 23},
    }
    assert len(requests) == 1
    assert str(requests[0].url) == openrouter.API_URL
    assert requests[0].headers["Authorization"] == "Bearer test-key"
    assert requests[0].extensions["timeout"]["read"] == openrouter.TIMEOUT_SECONDS
    sent = json.loads(requests[0].content)
    assert sent["model"] == model
    assert sent["messages"] == [{"role": "user", "content": "Hi"}]


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(429, json={"error": {"code": 429, "message": "limit"}}),
        httpx.Response(200, json={"error": {"code": 502, "message": "down"}}),
        httpx.Response(200, json={"choices": [], "usage": {}}),
        httpx.Response(
            200,
            json={
                **COMPLETED,
                "choices": [{"finish_reason": "length", "message": {"content": "Hel"}}],
            },
        ),
        httpx.Response(
            200,
            json={
                **COMPLETED,
                "choices": [{"finish_reason": "stop", "message": {"content": None}}],
            },
        ),
        httpx.Response(200, json={"choices": COMPLETED["choices"]}),
        httpx.Response(200, content=b"<html>"),
    ],
    ids=[
        "rate-limit",
        "error-in-200",
        "no-choices",
        "truncated",
        "empty-answer",
        "no-usage",
        "not-json",
    ],
)
def test_openrouter_failure_returns_502(mock_openrouter, response):
    mock_openrouter(response)

    result = ask()

    assert result.status_code == 502
    assert result.json() == {"detail": "Provider failed"}


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (httpx.ReadTimeout("timeout"), 504),
        (httpx.ConnectError("no connection"), 502),
    ],
)
def test_openrouter_transport_error(mock_openrouter, error, status_code):
    mock_openrouter(error=error)

    assert ask().status_code == status_code


def test_missing_openrouter_key_does_not_reach_provider(mock_openrouter, monkeypatch):
    requests = mock_openrouter(httpx.Response(200, json=COMPLETED))
    monkeypatch.delenv("OPENROUTER_API_KEY")

    assert ask().status_code == 502
    assert requests == []


def test_unknown_model_does_not_reach_provider(mock_openrouter):
    requests = mock_openrouter(httpx.Response(200, json=COMPLETED))

    response = ask(model="unknown")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "model"]
    assert requests == []


def test_missing_model_does_not_reach_provider(mock_openrouter):
    requests = mock_openrouter(httpx.Response(200, json=COMPLETED))

    response = TestClient(app).post("/api/chat/completions", json={"message": "Hi"})

    assert response.status_code == 422
    assert requests == []


def test_openrouter_error_log_has_no_sensitive_data(mock_openrouter, caplog):
    mock_openrouter(httpx.Response(500, json={"error": {"message": "secret details"}}))

    ask("secret prompt")

    assert "OpenRouter returned HTTP 500" in caplog.text
    assert "secret" not in caplog.text
    assert "test-key" not in caplog.text
