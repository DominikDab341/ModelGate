import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from gateway.providers import gemini, openrouter
from gateway.providers.errors import ProviderError, ProviderTimeout
from gateway.schemas import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)

app = FastAPI(title="ModelGate")

MODELS = {
    gemini.MODEL: gemini.ask,
    openrouter.MODEL: openrouter.ask,
}


@app.exception_handler(ProviderError)
def handle_provider_error(request: Request, error: ProviderError) -> JSONResponse:
    logger.warning("Provider error: %s", error)
    if isinstance(error, ProviderTimeout):
        return JSONResponse({"detail": "Provider timed out"}, status_code=504)
    return JSONResponse({"detail": "Provider failed"}, status_code=502)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat/completions")
def create_chat_completions(request: ChatRequest) -> ChatResponse:
    ask = MODELS.get(request.model)
    if ask is None:
        raise HTTPException(status_code=422, detail="Unknown model")
    return ask(request.message)
