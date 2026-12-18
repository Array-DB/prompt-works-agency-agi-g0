"""Opt-in text-only research providers. Imports do not perform I/O."""
from .contracts import ProviderError, ProviderSpec, TextProvider, TextRequest, TextResponse
from .deterministic import DeterministicTextProvider
from .openai_responses import OpenAIResponsesProvider

__all__ = [
    "ProviderError", "ProviderSpec", "TextProvider", "TextRequest", "TextResponse",
    "DeterministicTextProvider", "OpenAIResponsesProvider",
]
