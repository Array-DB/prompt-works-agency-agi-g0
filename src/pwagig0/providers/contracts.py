"""M5 text-only research provider contracts; no runtime tool execution."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


def _identifier(name: str, value: str) -> None:
    if (not isinstance(value, str) or not value.strip() or len(value) > 160
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise ValueError(f"Invalid {name}")


def _integer(name: str, value: int, low: int, high: int) -> None:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be in [{low}, {high}]")


@dataclass(frozen=True)
class ProviderSpec:
    provider_id: str
    model_id: str
    usage_kind: str

    def __post_init__(self) -> None:
        _identifier("provider ID", self.provider_id)
        _identifier("model ID", self.model_id)
        if self.usage_kind not in {"provider_reported_tokens", "utf8_byte_proxy"}:
            raise ValueError("Explicit supported usage kind required")


@dataclass(frozen=True)
class TextRequest:
    instructions: str
    input_text: str
    max_output_tokens: int
    trial_seed: int

    def __post_init__(self) -> None:
        for name in ("instructions", "input_text"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or len(value.encode("utf-8")) > 16384:
                raise ValueError(f"Invalid bounded {name}")
        _integer("max_output_tokens", self.max_output_tokens, 16, 4096)
        _integer("trial_seed", self.trial_seed, 0, 2**64-1)

    @property
    def input_bytes(self) -> int:
        return len(self.instructions.encode("utf-8")) + len(self.input_text.encode("utf-8"))


@dataclass(frozen=True)
class TextResponse:
    model_id: str
    status: str
    text: str | None
    input_units: int | None
    output_units: int | None

    def __post_init__(self) -> None:
        _identifier("returned model ID", self.model_id)
        if self.status not in {"completed", "incomplete", "refused", "invalid"}:
            raise ValueError("Invalid response status")
        if self.status == "completed":
            if not isinstance(self.text, str) or len(self.text.encode("utf-8")) > 8192:
                raise ValueError("Expected bounded completed text")
        elif self.text is not None:
            raise ValueError("Non-completed responses cannot expose text")
        if (self.input_units is None) != (self.output_units is None):
            raise ValueError("Usage is either completely present or unknown")
        if self.input_units is not None:
            _integer("input_units", self.input_units, 0, 10**9)
            _integer("output_units", self.output_units, 0, 10**9)


class TextProvider(Protocol):
    """Trusted implementation. It must not access labels, run tools, or alter state."""

    @property
    def spec(self) -> ProviderSpec: ...

    def generate(self, request: TextRequest) -> TextResponse: ...


class ProviderError(RuntimeError):
    """Sanitized provider failure; no credentials, response body or prompt text."""
