"""
Multi-provider LLM abstraction layer.
Supports OpenAI, Anthropic, and Google Gemini with a unified interface.
"""

import time
import logging
from dataclasses import dataclass, field
from typing import Generator
from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    tokens_input: int = 0
    tokens_output: int = 0
    latency_ms: float = 0
    cost: float = 0
    finish_reason: str = ""


@dataclass
class LLMStreamChunk:
    content: str = ""
    is_done: bool = False
    finish_reason: str = ""


@dataclass
class ModelConfig:
    provider: str = "openai"
    model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 4096
    system_prompt: str = "You are a helpful AI assistant."


class LLMProvider:
    """Base class for LLM providers."""

    def complete(self, messages: list[dict], config: ModelConfig) -> LLMResponse:
        raise NotImplementedError

    def stream(self, messages: list[dict], config: ModelConfig) -> Generator[LLMStreamChunk, None, None]:
        raise NotImplementedError


class OpenAIProvider(LLMProvider):
    def __init__(self):
        from openai import OpenAI

        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def complete(self, messages: list[dict], config: ModelConfig) -> LLMResponse:
        start = time.time()
        response = self.client.chat.completions.create(
            model=config.model,
            messages=messages,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
        )
        latency = (time.time() - start) * 1000
        choice = response.choices[0]
        usage = response.usage

        return LLMResponse(
            content=choice.message.content or "",
            model=config.model,
            provider="openai",
            tokens_input=usage.prompt_tokens if usage else 0,
            tokens_output=usage.completion_tokens if usage else 0,
            latency_ms=latency,
            finish_reason=choice.finish_reason or "",
        )

    def stream(self, messages: list[dict], config: ModelConfig) -> Generator[LLMStreamChunk, None, None]:
        stream = self.client.chat.completions.create(
            model=config.model,
            messages=messages,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta and delta.content:
                yield LLMStreamChunk(content=delta.content)
            if chunk.choices and chunk.choices[0].finish_reason:
                yield LLMStreamChunk(is_done=True, finish_reason=chunk.choices[0].finish_reason)


class AnthropicProvider(LLMProvider):
    def __init__(self):
        import anthropic

        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    def complete(self, messages: list[dict], config: ModelConfig) -> LLMResponse:
        start = time.time()
        system_msg = config.system_prompt
        chat_messages = [m for m in messages if m["role"] != "system"]

        response = self.client.messages.create(
            model=config.model,
            max_tokens=config.max_tokens,
            system=system_msg,
            messages=chat_messages,
            temperature=config.temperature,
        )
        latency = (time.time() - start) * 1000

        content = response.content[0].text if response.content else ""
        return LLMResponse(
            content=content,
            model=config.model,
            provider="anthropic",
            tokens_input=response.usage.input_tokens,
            tokens_output=response.usage.output_tokens,
            latency_ms=latency,
            finish_reason=response.stop_reason or "",
        )

    def stream(self, messages: list[dict], config: ModelConfig) -> Generator[LLMStreamChunk, None, None]:
        system_msg = config.system_prompt
        chat_messages = [m for m in messages if m["role"] != "system"]

        with self.client.messages.stream(
            model=config.model,
            max_tokens=config.max_tokens,
            system=system_msg,
            messages=chat_messages,
            temperature=config.temperature,
        ) as stream:
            for text in stream.text_stream:
                yield LLMStreamChunk(content=text)
            yield LLMStreamChunk(is_done=True, finish_reason="end_turn")


class GoogleProvider(LLMProvider):
    def __init__(self):
        import google.generativeai as genai

        genai.configure(api_key=settings.GOOGLE_API_KEY)
        self.genai = genai

    def complete(self, messages: list[dict], config: ModelConfig) -> LLMResponse:
        start = time.time()
        model = self.genai.GenerativeModel(config.model)
        contents = self._convert_messages(messages)

        response = model.generate_content(
            contents,
            generation_config=self.genai.GenerationConfig(
                temperature=config.temperature,
                max_output_tokens=config.max_tokens,
            ),
        )
        latency = (time.time() - start) * 1000

        return LLMResponse(
            content=response.text or "",
            model=config.model,
            provider="google",
            latency_ms=latency,
            finish_reason="stop",
        )

    def stream(self, messages: list[dict], config: ModelConfig) -> Generator[LLMStreamChunk, None, None]:
        model = self.genai.GenerativeModel(config.model)
        contents = self._convert_messages(messages)

        response = model.generate_content(
            contents,
            generation_config=self.genai.GenerationConfig(
                temperature=config.temperature,
                max_output_tokens=config.max_tokens,
            ),
            stream=True,
        )
        for chunk in response:
            if chunk.text:
                yield LLMStreamChunk(content=chunk.text)
        yield LLMStreamChunk(is_done=True, finish_reason="stop")

    def _convert_messages(self, messages: list[dict]) -> list[dict]:
        contents = []
        for msg in messages:
            role = "user" if msg["role"] in ("user", "system") else "model"
            contents.append({"role": role, "parts": [msg["content"]]})
        return contents


# ── Provider Factory ─────────────────────────────────────────

_provider_cache: dict[str, LLMProvider] = {}


def get_provider(provider_name: str) -> LLMProvider:
    """Get or create an LLM provider instance."""
    if provider_name not in _provider_cache:
        providers = {
            "openai": OpenAIProvider,
            "anthropic": AnthropicProvider,
            "google": GoogleProvider,
        }
        if provider_name not in providers:
            raise ValueError(f"Unknown provider: {provider_name}. Choose from: {list(providers.keys())}")
        _provider_cache[provider_name] = providers[provider_name]()
    return _provider_cache[provider_name]


def get_default_config() -> ModelConfig:
    """Get default model configuration from Django settings."""
    return ModelConfig(
        provider=settings.DEFAULT_LLM_PROVIDER,
        model=settings.DEFAULT_MODEL,
    )
