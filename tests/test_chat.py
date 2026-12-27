import json

import httpx
import pytest
from fastapi.testclient import TestClient

from gateway.main import PROVIDERS, app
from gateway.providers import gemini
from gateway.schemas import Model


@pytest.fixture
def mock_gemini(monkeypatch):
    def install(
        status_code: int = 200,
        body: object = None,
        *,
        content: bytes | None = None,
        error: httpx.RequestError | None = None,
    ) -> list[httpx.Request]:
        requests = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            if error is not None:
                raise error
            if content is not None:
                return httpx.Response(status_code, content=content)
            return httpx.Response(status_code, json=body)

        client = httpx.Client(transport=httpx.MockTransport(handler))
        monkeypatch.setattr(httpx, "post", client.post)
        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        return requests

    return install


def test_every_model_has_a_provider():
    assert set(PROVIDERS) == set(Model)


@pytest.mark.parametrize(
    ("thought_usage", "output_tokens"),
    [
        ({"total_thought_tokens": 49}, 72),
        ({}, 23),
    ],
)
def test_chat_returns_answer_model_and_usage(mock_gemini, thought_usage, output_tokens):
    requests = mock_gemini(
        200,
        {
            "status": "completed",
            "steps": [
                {"type": "thought", "signature": "abc"},
                {
                    "type": "model_output",
                    "content": [
                        {"type": "text", "text": "Hello "},
                        {"type": "text", "text": "there"},
                    ],
                },
            ],
            "usage": {
                "total_input_tokens": 7,
                "total_output_tokens": 23,
                **thought_usage,
            },
        },
    )

    response = TestClient(app).post(
        "/api/chat/completions", json={"model": Model.GEMINI_3_6_FLASH, "message": "Hi"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Hello there",
        "model": Model.GEMINI_3_6_FLASH,
        "usage": {"input_tokens": 7, "output_tokens": output_tokens},
    }
    assert len(requests) == 1


@pytest.mark.parametrize(
    "model",
    [Model.GEMINI_3_8_FLASH, Model.GEMINI_3_6_FLASH, Model.GEMINI_3_5_FLASH_LITE],
)
def test_selected_gemini_model_is_sent_and_returned(mock_gemini, model):
    requests = mock_gemini(
        200,
        {
            "status": "completed",
            "steps": [
                {"type": "model_output", "content": [{"type": "text", "text": "Hello"}]}
            ],
            "usage": {"total_input_tokens": 7, "total_output_tokens": 23},
        },
    )

    response = TestClient(app).post(
        "/api/chat/completions", json={"model": model, "message": "Hi"}
    )

    assert response.json()["model"] == model
    assert json.loads(requests[0].content)["model"] == model


def test_empty_message_does_not_reach_provider(mock_gemini):
    requests = mock_gemini(200, {"steps": []})

    response = TestClient(app).post(
        "/api/chat/completions", json={"model": Model.GEMINI_3_6_FLASH, "message": "  "}
    )

    assert response.status_code == 422
    assert requests == []


@pytest.mark.parametrize(
    ("status_code", "body"),
    [
        (500, {"error": {"message": "secret provider details"}}),
        (
            200,
            {
                "status": "incomplete",
                "steps": [
                    {
                        "type": "model_output",
                        "content": [{"type": "text", "text": "Hel"}],
                    }
                ],
            },
        ),
        (200, {"status": "completed", "steps": []}),
        (
            200,
            {
                "status": "completed",
                "steps": [
                    {
                        "type": "model_output",
                        "content": [{"type": "text", "text": "Hello"}],
                    }
                ],
            },
        ),
        (200, {"unexpected": "format"}),
        (200, []),
    ],
)
def test_provider_failure_returns_502(mock_gemini, status_code, body):
    requests = mock_gemini(status_code, body)

    response = TestClient(app).post(
        "/api/chat/completions", json={"model": Model.GEMINI_3_6_FLASH, "message": "Hi"}
    )

    assert response.status_code == 502
    assert response.json() == {"detail": "Provider failed"}
    assert len(requests) == 1


@pytest.mark.parametrize(
    ("error", "status_code", "detail"),
    [
        (httpx.ReadTimeout("timeout"), 504, "Provider timed out"),
        (httpx.ConnectTimeout("timeout"), 504, "Provider timed out"),
        (httpx.ConnectError("no connection"), 502, "Provider failed"),
    ],
)
def test_transport_error(mock_gemini, error, status_code, detail):
    mock_gemini(error=error)

    response = TestClient(app).post(
        "/api/chat/completions", json={"model": Model.GEMINI_3_6_FLASH, "message": "Hi"}
    )

    assert response.status_code == status_code
    assert response.json() == {"detail": detail}


def test_non_json_response_returns_502(mock_gemini):
    mock_gemini(200, content=b"<html>")

    response = TestClient(app).post(
        "/api/chat/completions", json={"model": Model.GEMINI_3_6_FLASH, "message": "Hi"}
    )

    assert response.status_code == 502


@pytest.mark.parametrize("api_key", [None, ""])
def test_missing_api_key_does_not_reach_provider(mock_gemini, monkeypatch, api_key):
    requests = mock_gemini(200, {"status": "completed", "steps": []})
    if api_key is None:
        monkeypatch.delenv("GEMINI_API_KEY")
    else:
        monkeypatch.setenv("GEMINI_API_KEY", api_key)

    response = TestClient(app).post(
        "/api/chat/completions", json={"model": Model.GEMINI_3_6_FLASH, "message": "Hi"}
    )

    assert response.status_code == 502
    assert requests == []


def test_provider_call_has_timeout(mock_gemini):
    requests = mock_gemini(
        200,
        {
            "status": "completed",
            "steps": [
                {"type": "model_output", "content": [{"type": "text", "text": "Hello"}]}
            ],
            "usage": {"total_input_tokens": 7, "total_output_tokens": 23},
        },
    )

    gemini.ask(Model.GEMINI_3_6_FLASH, "Hi")

    assert requests[0].extensions["timeout"]["read"] == gemini.TIMEOUT_SECONDS


def test_provider_error_log_has_no_sensitive_data(mock_gemini, caplog):
    mock_gemini(500, {"error": {"message": "secret provider details"}})

    TestClient(app).post(
        "/api/chat/completions",
        json={"model": Model.GEMINI_3_6_FLASH, "message": "secret prompt"},
    )

    assert "Gemini returned HTTP 500" in caplog.text
    assert "secret" not in caplog.text
    assert "test-key" not in caplog.text
