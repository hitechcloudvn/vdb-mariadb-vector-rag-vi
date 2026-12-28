"""Minimal client for the OpenAI-compatible HiTechCloud AI gateway."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import httpx

DEFAULT_URL = "https://ai-hub.hitechcloud.vn/gateway/v1"


class GatewayError(RuntimeError):
    """The gateway returned an error or an unexpected payload."""


class ConfigError(RuntimeError):
    """A required setting is missing."""


@dataclass(frozen=True)
class GatewaySettings:
    """Gateway settings. Model names are never hard-coded: list ``/models`` and choose."""

    base_url: str
    api_key: str
    embed_model: str | None = None
    chat_model: str | None = None
    rerank_model: str | None = None
    timeout: float = 60.0

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> GatewaySettings:
        env = os.environ if env is None else env
        key = env.get("HITECHCLOUD_AI_KEY", "").strip()
        if not key:
            raise ConfigError(
                "HITECHCLOUD_AI_KEY is not set (create a key at https://ai-hub.hitechcloud.vn)"
            )
        return cls(
            base_url=env.get("HITECHCLOUD_AI_URL", DEFAULT_URL).rstrip("/"),
            api_key=key,
            embed_model=env.get("HITECHCLOUD_AI_EMBED_MODEL") or None,
            chat_model=env.get("HITECHCLOUD_AI_CHAT_MODEL") or None,
            rerank_model=env.get("HITECHCLOUD_AI_RERANK_MODEL") or None,
            timeout=float(env.get("HITECHCLOUD_AI_TIMEOUT", "60")),
        )


def require_model(value: str | None, variable: str) -> str:
    if not value:
        raise ConfigError(f"{variable} is not set; list available models with `vdb-rag models`")
    return value


class HiTechCloudGateway:
    """Calls ``/embeddings``, ``/chat/completions``, ``/rerank`` and ``/models``."""

    def __init__(self, settings: GatewaySettings, client: httpx.Client | None = None) -> None:
        self.settings = settings
        self._client = client or httpx.Client(timeout=settings.timeout)

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.settings.api_key}"}

    def _request(self, method: str, path: str, payload: Mapping[str, Any] | None = None) -> Any:
        url = f"{self.settings.base_url}{path}"
        try:
            response = self._client.request(method, url, json=payload, headers=self._headers())
        except httpx.HTTPError as exc:
            raise GatewayError(f"{method} {path} failed: {exc}") from exc
        if response.status_code >= 400:
            raise GatewayError(
                f"{method} {path} -> HTTP {response.status_code}: {response.text[:300]}"
            )
        try:
            return response.json()
        except ValueError as exc:
            raise GatewayError(f"{method} {path} returned invalid JSON") from exc

    def models(self) -> list[str]:
        data = self._request("GET", "/models")
        return sorted(str(item["id"]) for item in data.get("data", []))

    def embeddings(self, model: str, inputs: Sequence[str]) -> list[list[float]]:
        data = self._request("POST", "/embeddings", {"model": model, "input": list(inputs)})
        items = sorted(data.get("data", []), key=lambda item: int(item.get("index", 0)))
        if len(items) != len(inputs):
            raise GatewayError(f"expected {len(inputs)} embeddings, got {len(items)}")
        return [[float(x) for x in item["embedding"]] for item in items]

    def chat(
        self, model: str, messages: Sequence[Mapping[str, str]], temperature: float = 0.2
    ) -> str:
        payload = {"model": model, "messages": list(messages), "temperature": temperature}
        data = self._request("POST", "/chat/completions", payload)
        try:
            return str(data["choices"][0]["message"]["content"]).strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise GatewayError("chat response has no choices[0].message.content") from exc

    def rerank(
        self, model: str, query: str, documents: Sequence[str], top_n: int
    ) -> list[tuple[int, float]]:
        payload = {"model": model, "query": query, "documents": list(documents), "top_n": top_n}
        data = self._request("POST", "/rerank", payload)
        results = data.get("results", [])
        return [(int(r["index"]), float(r["relevance_score"])) for r in results]
