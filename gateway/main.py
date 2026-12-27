import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from gateway.providers import gemini, openrouter
from gateway.providers.errors import ProviderError, ProviderTimeout
from gateway.schemas import ChatRequest, ChatResponse, Model

logger = logging.getLogger(__name__)

app = FastAPI(title="ModelGate")

PROVIDERS = {
    Model.GEMINI_3_8_FLASH: gemini,
    Model.GEMINI_3_6_FLASH: gemini,
    Model.GEMINI_3_5_FLASH_LITE: gemini,
    Model.NEMOTRON_3_5_LIGHTNING: openrouter,
    Model.NEMOTRON_3_5_SUPER_VL: openrouter,
    Model.NEMOTRON_3_NANO_OMNI: openrouter,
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
    provider = PROVIDERS[request.model]
    return provider.ask(request.model, request.message)
