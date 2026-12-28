"""Pluggable embedders: HiTechCloud gateway or a deterministic offline hash embedder."""

from __future__ import annotations

import hashlib
import itertools
import math
import os
from collections.abc import Mapping, Sequence
from typing import Protocol

from vdb_rag.gateway import ConfigError, GatewaySettings, HiTechCloudGateway, require_model
from vdb_rag.text import tokens


class Embedder(Protocol):
    @property
    def dimensions(self) -> int: ...

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector))
    return [x / norm for x in vector] if norm else vector


class HashEmbedder:
    """Deterministic feature-hashing embedder for tests and offline demos.

    Hashes diacritic-folded unigrams and bigrams into ``dimensions`` signed
    buckets. It captures lexical overlap only — use a real model for semantics.
    """

    def __init__(self, dimensions: int = 384) -> None:
        if dimensions < 8:
            raise ValueError("dimensions must be >= 8")
        self._dimensions = dimensions

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _features(self, text: str) -> list[str]:
        words = tokens(text)
        return words + [f"{a}_{b}" for a, b in itertools.pairwise(words)]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self._dimensions
        for feature in self._features(text):
            digest = hashlib.blake2b(feature.encode(), digest_size=8).digest()
            value = int.from_bytes(digest, "big")
            sign = 1.0 if value & 1 else -1.0
            vector[(value >> 1) % self._dimensions] += sign
        return _l2_normalize(vector)

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]


class HiTechCloudEmbedder:
    """Embeddings from the HiTechCloud AI gateway (``POST /embeddings``)."""

    def __init__(
        self,
        gateway: HiTechCloudGateway,
        model: str,
        dimensions: int | None = None,
        batch_size: int = 32,
    ) -> None:
        self._gateway = gateway
        self._model = model
        self._dimensions = dimensions
        self._batch_size = batch_size

    @property
    def dimensions(self) -> int:
        if self._dimensions is None:
            self._dimensions = len(self._gateway.embeddings(self._model, ["dimension probe"])[0])
        return self._dimensions

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            batch = texts[start : start + self._batch_size]
            out.extend(_l2_normalize(v) for v in self._gateway.embeddings(self._model, batch))
        return out


def embedder_from_env(env: Mapping[str, str] | None = None) -> Embedder:
    """Build the embedder selected by ``VDB_RAG_EMBEDDER`` (``hitechcloud`` or ``hash``)."""
    env = os.environ if env is None else env
    kind = env.get("VDB_RAG_EMBEDDER", "hitechcloud").strip().lower()
    if kind == "hash":
        return HashEmbedder(int(env.get("VDB_RAG_HASH_DIM", "384")))
    if kind == "hitechcloud":
        settings = GatewaySettings.from_env(env)
        model = require_model(settings.embed_model, "HITECHCLOUD_AI_EMBED_MODEL")
        dim = env.get("HITECHCLOUD_AI_EMBED_DIM")
        return HiTechCloudEmbedder(HiTechCloudGateway(settings), model, int(dim) if dim else None)
    raise ConfigError(f"unknown VDB_RAG_EMBEDDER={kind!r} (use 'hitechcloud' or 'hash')")
