from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

CollectionKind = Literal["word", "quote", "riddle", "method"]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class WordPayload(Payload):
    term: str = Field(min_length=1)
    definition: str = Field(min_length=1)
    example: str = Field(min_length=1)


class QuotePayload(Payload):
    text: str = Field(min_length=1)
    author: str = Field(min_length=1)
    source: str | None = Field(default=None, min_length=1)


class RiddlePayload(Payload):
    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)
    hint: str | None = Field(default=None, min_length=1)


class MethodPayload(Payload):
    title: str = Field(min_length=1, max_length=100)
    summary: str = Field(min_length=1, max_length=240)
    steps: list[Annotated[str, Field(min_length=1, max_length=240)]] = Field(
        min_length=1, max_length=5
    )
    example: str = Field(min_length=1, max_length=500)
    pitfall: str | None = Field(default=None, min_length=1, max_length=300)
    source: str | None = Field(default=None, min_length=1, max_length=300)


PAYLOAD_MODELS: dict[str, type[Payload]] = {
    "word": WordPayload,
    "quote": QuotePayload,
    "riddle": RiddlePayload,
    "method": MethodPayload,
}


def validate_payload(kind: str, payload: dict) -> dict:
    return PAYLOAD_MODELS[kind].model_validate(payload).model_dump(mode="json")
