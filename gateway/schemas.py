from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, StringConstraints


class Model(StrEnum):
    GEMINI_3_8_FLASH = "gemini-3.8-flash"
    GEMINI_3_6_FLASH = "gemini-3.6-flash"
    GEMINI_3_5_FLASH_LITE = "gemini-3.5-flash-lite"
    NEMOTRON_3_5_LIGHTNING = "nvidia/nemotron-3.5-lightning:free"
    NEMOTRON_3_5_SUPER_VL = "nvidia/nemotron-3.5-super-vl:free"
    NEMOTRON_3_NANO_OMNI = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"


class Usage(BaseModel):
    input_tokens: int
    output_tokens: int


class ChatRequest(BaseModel):
    model: Model
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ChatResponse(BaseModel):
    answer: str
    model: Model
    usage: Usage
