from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from pymysql.connections import Connection

from vdb_rag.db import connect
from vdb_rag.embedders import HashEmbedder
from vdb_rag.ingest import ingest, iter_documents
from vdb_rag.store import VectorStore

CORPUS = Path(__file__).resolve().parents[2] / "corpus" / "vi"
DSN = os.environ.get("VDB_RAG_TEST_DSN", "")

pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def dsn() -> str:
    if not DSN:
        pytest.skip("VDB_RAG_TEST_DSN not set (needs MariaDB 11.8)")
    return DSN


@pytest.fixture
def conn(dsn: str) -> Iterator[Connection[Any]]:
    connection = connect(dsn)
    yield connection
    connection.close()


@pytest.fixture
def embedder() -> HashEmbedder:
    return HashEmbedder(256)


@pytest.fixture
def store(conn: Connection[Any], embedder: HashEmbedder) -> Iterator[VectorStore]:
    table = f"t_{uuid.uuid4().hex[:12]}"
    vs = VectorStore(conn, embedder.dimensions, table)
    vs.create_schema(m=6)
    yield vs
    with conn.cursor() as cur:
        cur.execute(f"DROP TABLE IF EXISTS `{table}`")
    conn.commit()


@pytest.fixture
def loaded(store: VectorStore, embedder: HashEmbedder) -> VectorStore:
    ingest(store, embedder, iter_documents([CORPUS]), max_chars=300)
    return store
