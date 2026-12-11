"""Provider-agnostic LLM interface.

The pipeline only ever calls `LLMProvider.generate_json`, which:
* sends a system prompt + user content (no tools are ever exposed to the model),
* asks for a single JSON object,
* validates it against a Pydantic model (invalid output → one repair retry → error).

Adding a provider means implementing `_complete`. Nothing else in the codebase knows which vendor is used.
"""
from __future__ import annotations

import json
import logging
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

log = logging.getLogger("adhyay.llm")
M = TypeVar("M", bound=BaseModel)


class LLMError(RuntimeError):
    pass


class LLMNotConfigured(LLMError):
    pass


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0

    def add(self, other: "Usage") -> None:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def _extract_json(text: str) -> str:
    text = _FENCE.sub("", text.strip())
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise LLMError("Model did not return a JSON object")
    return text[start : end + 1]


RETRYABLE = {429, 500, 502, 503, 504}


def post_with_retry(url: str, **kwargs) -> httpx.Response:
    """Retry busy / rate-limited providers (common on free tiers): waits 5s, 15s, 30s, 60s."""
    r = None
    for wait in (5, 15, 30, 60, None):
        try:
            r = httpx.post(url, **kwargs)
        except httpx.TransportError:
            if wait is None:
                raise LLMError("Could not reach the AI provider")
            time.sleep(wait)
            continue
        if r.status_code not in RETRYABLE or wait is None:
            return r
        log.warning("llm.retry status=%s wait=%ss", r.status_code, wait)
        time.sleep(wait)
    return r


class LLMProvider(ABC):
    name = "abstract"

    def __init__(self) -> None:
        self.usage = Usage()

    @abstractmethod
    def _complete(self, system: str, user: str, model: str, max_tokens: int) -> tuple[str, Usage]:
        ...

    def generate_json(self, *, system: str, user: str, schema: type[M], tier: str = "reasoning",
                      max_tokens: int | None = None) -> M:
        s = get_settings()
        model = s.llm_model_reasoning if tier == "reasoning" else s.llm_model_fast
        max_tokens = max_tokens or s.llm_max_output_tokens
        schema_hint = json.dumps(schema.model_json_schema(), separators=(",", ":"))
        full_system = (f"{system}\n\nRespond with ONE JSON object only, no prose, matching this JSON Schema:\n{schema_hint}")
        prompt = user
        last_err: Exception | None = None
        for attempt in range(2):
            text, usage = self._complete(full_system, prompt, model, max_tokens)
            self.usage.add(usage)
            try:
                return schema.model_validate_json(_extract_json(text))
            except (ValidationError, LLMError, ValueError) as exc:
                last_err = exc
                log.warning("llm.invalid_json attempt=%s schema=%s error=%s", attempt, schema.__name__, str(exc)[:300])
                prompt = (f"{user}\n\nYour previous reply was not valid for the schema "
                          f"({str(exc)[:500]}). Return only the corrected JSON object.")
        raise LLMError(f"Model output failed validation for {schema.__name__}: {last_err}")


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def _complete(self, system: str, user: str, model: str, max_tokens: int) -> tuple[str, Usage]:
        s = get_settings()
        url = (s.llm_base_url or "https://api.anthropic.com").rstrip("/") + "/v1/messages"
        r = post_with_retry(url, timeout=s.llm_timeout_seconds, headers={
            "x-api-key": s.llm_api_key.get_secret_value(), "anthropic-version": "2023-06-01",
            "content-type": "application/json"},
            json={"model": model, "max_tokens": max_tokens, "system": system,
                  "messages": [{"role": "user", "content": user}]})
        if r.status_code >= 400:
            log.error("llm.api_error status=%s body=%s", r.status_code, r.text[:300])
            raise LLMError(f"Anthropic API error {r.status_code}")
        data = r.json()
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        u = data.get("usage", {})
        return text, Usage(u.get("input_tokens", 0), u.get("output_tokens", 0))


class OpenAICompatibleProvider(LLMProvider):
    name = "openai_compatible"

    def _complete(self, system: str, user: str, model: str, max_tokens: int) -> tuple[str, Usage]:
        s = get_settings()
        if not s.llm_base_url:
            raise LLMNotConfigured("LLM_BASE_URL is required for openai_compatible")
        r = post_with_retry(s.llm_base_url.rstrip("/") + "/chat/completions", timeout=s.llm_timeout_seconds,
                            headers={"authorization": f"Bearer {s.llm_api_key.get_secret_value()}"},
                            json={"model": model, "max_tokens": max_tokens, "response_format": {"type": "json_object"},
                                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
        if r.status_code >= 400:
            log.error("llm.api_error status=%s body=%s", r.status_code, r.text[:300])
            raise LLMError(f"LLM API error {r.status_code}")
        data = r.json()
        u = data.get("usage", {})
        return data["choices"][0]["message"]["content"], Usage(u.get("prompt_tokens", 0), u.get("completion_tokens", 0))


_override: LLMProvider | None = None


def set_llm_override(provider: LLMProvider | None) -> None:
    """Tests inject a scripted provider here. Production never calls this."""
    global _override
    _override = provider


def get_llm() -> LLMProvider:
    if _override is not None:
        return _override
    s = get_settings()
    if s.llm_provider == "disabled" or not s.llm_api_key.get_secret_value():
        raise LLMNotConfigured("No LLM provider configured. Set LLM_PROVIDER and LLM_API_KEY.")
    return AnthropicProvider() if s.llm_provider == "anthropic" else OpenAICompatibleProvider()