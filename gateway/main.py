from fastapi import FastAPI

from gateway.providers import gemini
from gateway.schemas import ChatRequest, ChatResponse

app = FastAPI(title="ModelGate")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat/completions")
def create_chat_completions(request: ChatRequest) -> ChatResponse:
    # TODO: return 502 when the provider fails (currently a generic 500).
    return ChatResponse(answer=gemini.ask(request.message))
