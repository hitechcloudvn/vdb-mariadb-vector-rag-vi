"""Hybrid retrieval: vector + FULLTEXT fused with Reciprocal Rank Fusion, optional rerank."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import Protocol

from vdb_rag.embedders import Embedder
from vdb_rag.gateway import HiTechCloudGateway
from vdb_rag.store import Hit, VectorStore


class Reranker(Protocol):
    def rerank(self, query: str, hits: Sequence[Hit], top_n: int) -> list[Hit]: ...


def reciprocal_rank_fusion(rankings: Sequence[Sequence[Hit]], k: int = 60) -> list[Hit]:
    """Fuse ranked lists: score(d) = sum(1 / (k + rank)). Ties keep first-seen order."""
    scores: dict[int, float] = {}
    first: dict[int, Hit] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1.0 / (k + rank)
            first.setdefault(hit.chunk_id, hit)
    ordered = sorted(first, key=lambda cid: scores[cid], reverse=True)
    return [replace(first[cid], score=scores[cid]) for cid in ordered]


class GatewayReranker:
    """Rerank with the gateway ``/rerank`` endpoint."""

    def __init__(self, gateway: HiTechCloudGateway, model: str) -> None:
        self._gateway = gateway
        self._model = model

    def rerank(self, query: str, hits: Sequence[Hit], top_n: int) -> list[Hit]:
        if not hits:
            return []
        ranked = self._gateway.rerank(self._model, query, [h.content for h in hits], top_n)
        return [replace(hits[i], score=score) for i, score in ranked if 0 <= i < len(hits)]


class HybridSearcher:
    def __init__(
        self, store: VectorStore, embedder: Embedder, reranker: Reranker | None = None
    ) -> None:
        self.store = store
        self.embedder = embedder
        self.reranker = reranker

    def search(self, query: str, k: int = 5, candidates: int = 20) -> list[Hit]:
        vector = self.embedder.embed([query])[0]
        semantic = self.store.vector_search(vector, candidates)
        lexical = self.store.fulltext_search(query, candidates)
        fused = reciprocal_rank_fusion([semantic, lexical])
        if self.reranker:
            return self.reranker.rerank(query, fused[:candidates], k)
        return fused[:k]
