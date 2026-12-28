"""Wire the components from environment variables."""

from __future__ import annotations

import os
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass

from vdb_rag.answer import Answerer
from vdb_rag.db import connect
from vdb_rag.embedders import Embedder, embedder_from_env
from vdb_rag.gateway import ConfigError, GatewaySettings, HiTechCloudGateway
from vdb_rag.search import GatewayReranker, HybridSearcher, Reranker
from vdb_rag.store import VectorStore


@dataclass
class Services:
    store: VectorStore
    embedder: Embedder
    searcher: HybridSearcher
    answerer: Answerer


def _gateway(env: Mapping[str, str]) -> HiTechCloudGateway | None:
    try:
        return HiTechCloudGateway(GatewaySettings.from_env(env))
    except ConfigError:
        return None


def dsn_from_env(env: Mapping[str, str]) -> str:
    dsn = env.get("VDB_RAG_DSN", "").strip()
    if not dsn:
        raise ConfigError("VDB_RAG_DSN is not set (e.g. mariadb://user:password@host:3306/db)")
    return dsn


@contextmanager
def services(
    env: Mapping[str, str] | None = None, embedder: Embedder | None = None
) -> Iterator[Services]:
    """Open a connection and build store, searcher and answerer; closes on exit."""
    env = os.environ if env is None else env
    embedder = embedder or embedder_from_env(env)
    gateway = _gateway(env)
    reranker: Reranker | None = None
    chat_model = None
    if gateway:
        if gateway.settings.rerank_model:
            reranker = GatewayReranker(gateway, gateway.settings.rerank_model)
        chat_model = gateway.settings.chat_model
    conn = connect(dsn_from_env(env))
    try:
        store = VectorStore(conn, embedder.dimensions, env.get("VDB_RAG_TABLE", "rag_chunks"))
        searcher = HybridSearcher(store, embedder, reranker)
        yield Services(store, embedder, searcher, Answerer(searcher, gateway, chat_model))
    finally:
        conn.close()
