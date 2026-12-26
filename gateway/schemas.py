from typing import Annotated

from pydantic import BaseModel, StringConstraints


class Usage(BaseModel):
    input_tokens: int
    output_tokens: int


class ChatRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ChatResponse(BaseModel):
    answer: str
    model: str
    usage: Usage
