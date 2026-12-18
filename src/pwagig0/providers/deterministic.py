"""Deterministic canonicalization control; explicitly NOT a language model."""
import json

from .contracts import ProviderSpec, TextRequest, TextResponse


class DeterministicTextProvider:
    @property
    def spec(self) -> ProviderSpec:
        return ProviderSpec("offline-fixture", "canonicalization-reference@1", "utf8_byte_proxy")

    def generate(self, request: TextRequest) -> TextResponse:
        data = json.loads(request.input_text)
        inputs = data["inputs"]
        result = sorted({s.strip().casefold() for s in inputs} - {""})
        text = json.dumps(result, ensure_ascii=True, separators=(",", ":"))
        units = len(text.encode("utf-8"))
        if units > request.max_output_tokens:
            return TextResponse(self.spec.model_id, "incomplete", None,
                                request.input_bytes, request.max_output_tokens)
        return TextResponse(self.spec.model_id, "completed", text, request.input_bytes, units)
