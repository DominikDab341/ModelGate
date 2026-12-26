import httpx
import pytest
from fastapi.testclient import TestClient

from gateway.main import app
from gateway.providers import gemini


@pytest.fixture
def mock_gemini(monkeypatch):
    def install(status_code: int, body: dict) -> list[httpx.Request]:
        requests = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(status_code, json=body)

        client = httpx.Client(transport=httpx.MockTransport(handler))
        monkeypatch.setattr(gemini.httpx, "post", client.post)
        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        return requests

    return install


def test_chat_returns_only_model_text(mock_gemini):
    requests = mock_gemini(
        200,
        {
            "steps": [
                {"type": "thought", "signature": "abc"},
                {
                    "type": "model_output",
                    "content": [
                        {"type": "text", "text": "Hello "},
                        {"type": "text", "text": "there"},
                    ],
                },
            ]
        },
    )

    response = TestClient(app).post("/api/chat/completions", json={"message": "Hi"})

    assert response.status_code == 200
    assert response.json() == {"answer": "Hello there"}
    assert len(requests) == 1


def test_empty_message_does_not_reach_provider(mock_gemini):
    requests = mock_gemini(200, {"steps": []})

    response = TestClient(app).post("/api/chat/completions", json={"message": "  "})

    assert response.status_code == 422
    assert requests == []


def test_provider_error_raises(mock_gemini):
    mock_gemini(500, {"error": {"message": "provider failed"}})

    with pytest.raises(httpx.HTTPStatusError):
        gemini.ask("Hi")
