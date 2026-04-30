from __future__ import annotations

from typing import Any

from pydantic import BaseModel
from temporalio.api.common.v1 import Payload
from temporalio.converter import (
    CompositePayloadConverter,
    DataConverter,
    DefaultPayloadConverter,
    JSONPlainPayloadConverter,
)


class PydanticJSONPayloadConverter(JSONPlainPayloadConverter):
    """JSON payload converter that round-trips Pydantic v2 BaseModel correctly.

    Why: Temporal's default JSON converter uses Python's json module, which would
    otherwise iterate str-Enum values character by character on the way back. By
    delegating to Pydantic's own model_dump_json/model_validate_json we get
    canonical JSON and full validation on both sides.
    """

    def to_payload(self, value: Any) -> Payload | None:
        if isinstance(value, BaseModel):
            data = value.model_dump_json().encode("utf-8")
            return Payload(
                metadata={"encoding": self.encoding.encode()},
                data=data,
            )
        return super().to_payload(value)

    def from_payload(self, payload: Payload, type_hint: type | None = None) -> Any:
        if (
            type_hint is not None
            and isinstance(type_hint, type)
            and issubclass(type_hint, BaseModel)
        ):
            return type_hint.model_validate_json(bytes(payload.data))
        return super().from_payload(payload, type_hint)


class PydanticPayloadConverter(CompositePayloadConverter):
    def __init__(self) -> None:
        defaults = list(DefaultPayloadConverter.default_encoding_payload_converters)
        replaced = [
            PydanticJSONPayloadConverter()
            if isinstance(c, JSONPlainPayloadConverter)
            else c
            for c in defaults
        ]
        super().__init__(*replaced)


pydantic_data_converter = DataConverter(
    payload_converter_class=PydanticPayloadConverter
)
