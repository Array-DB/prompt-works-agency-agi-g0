"""Explicit opt-in OpenAI Responses API adapter, isolated and text-only.

No SDK dependency, tools, redirects, retries, model-controlled URLs, or key logging.
The host supplies an API key and exact desired model ID; no network on import.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from .contracts import ProviderError, ProviderSpec, TextRequest, TextResponse, _integer

_ENDPOINT = "https://api.openai.com/v1/responses"
_MAX_BODY = 1_000_000


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ProviderError("redirect_blocked")


def _parse(payload: object) -> TextResponse:
    if not isinstance(payload, dict) or not isinstance(payload.get("model"), str):
        raise ProviderError("malformed_response")
    usage = payload.get("usage")
    input_units = output_units = None
    if isinstance(usage, dict):
        a, b = usage.get("input_tokens"), usage.get("output_tokens")
        if type(a) is int and 0 <= a <= 10**9 and type(b) is int and 0 <= b <= 10**9:
            input_units, output_units = a, b
    model = payload["model"]

    def response(status: str, text: str | None = None) -> TextResponse:
        try:
            return TextResponse(model, status, text, input_units, output_units)
        except (ValueError, UnicodeError):
            raise ProviderError("malformed_response") from None

    if payload.get("status") != "completed":
        return response("incomplete")
    output = payload.get("output")
    if not isinstance(output, list) or not 1 <= len(output) <= 64:
        return response("invalid")
    texts = []
    for item in output:
        if not isinstance(item, dict):
            return response("invalid")
        if item.get("type") == "reasoning":
            # Never collect or expose reasoning item content.
            continue
        if item.get("type") != "message" or item.get("role") != "assistant" or item.get("status") != "completed":
            return response("invalid")
        content = item.get("content")
        if not isinstance(content, list) or not 1 <= len(content) <= 64:
            return response("invalid")
        for part in content:
            if not isinstance(part, dict):
                return response("invalid")
            if part.get("type") == "refusal":
                return response("refused")
            if part.get("type") != "output_text" or not isinstance(part.get("text"), str):
                return response("invalid")
            texts.append(part["text"])
    if not texts:
        return response("invalid")
    text = "".join(texts)
    try:
        if len(text.encode("utf-8")) > 8192:
            return response("invalid")
    except UnicodeError:
        return response("invalid")
    return response("completed", text)


class OpenAIResponsesProvider:
    """Trusted host-supplied adapter; only explicit network opt-in permits calls."""

    def __init__(self, *, model_id: str, api_key: str, allow_network: bool = False,
                 timeout_seconds: int = 60) -> None:
        if allow_network is not True:
            raise PermissionError("Explicit host network opt-in required")
        if (not isinstance(api_key, str) or not api_key or len(api_key) > 512
                or any(not 33 <= ord(c) <= 126 for c in api_key)):
            raise ValueError("Expected host-supplied API key")
        _integer("timeout_seconds", timeout_seconds, 1, 120)
        self._spec = ProviderSpec("openai-responses", model_id, "provider_reported_tokens")
        self._api_key = api_key
        self._timeout = timeout_seconds

    @property
    def spec(self) -> ProviderSpec:
        return self._spec

    def generate(self, request: TextRequest) -> TextResponse:
        if not isinstance(request, TextRequest):
            raise TypeError("Expected typed TextRequest")
        body = json.dumps({
            "model": self.spec.model_id,
            "instructions": request.instructions,
            "input": request.input_text,
            "max_output_tokens": request.max_output_tokens,
            "store": False,
            "stream": False,
        }, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        http_request = urllib.request.Request(
            _ENDPOINT, data=body, method="POST",
            headers={"Authorization": "Bearer " + self._api_key, "Content-Type": "application/json"},
        )
        try:
            # Standard TLS validation; disable redirects to avoid forwarding credentials.
            opener = urllib.request.build_opener(_NoRedirect())
            with opener.open(http_request, timeout=self._timeout) as response:
                raw = response.read(_MAX_BODY + 1)
            if len(raw) > _MAX_BODY:
                raise ProviderError("response_body_limit")
            payload = json.loads(raw)
        except ProviderError:
            raise
        except (urllib.error.URLError, OSError, ValueError, UnicodeError, RecursionError):
            # The request may have incurred usage; do not retry or pretend zero cost.
            raise ProviderError("request_or_decode_failed") from None
        return _parse(payload)
