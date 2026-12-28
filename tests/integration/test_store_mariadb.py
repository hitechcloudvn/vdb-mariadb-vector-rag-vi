from __future__ import annotations

from typing import Any

import pytest
from pymysql.connections import Connection

from vdb_rag.answer import Answerer
from vdb_rag.embedders import HashEmbedder
from vdb_rag.search import HybridSearcher
from vdb_rag.store import COLLATION, Chunk, VectorStore

pytestmark = pytest.mark.integration


def test_schema_has_vector_and_fulltext_indexes(store: VectorStore, conn: Connection[Any]) -> None:
    with conn.cursor() as cur:
        cur.execute(f"SHOW CREATE TABLE `{store.table}`")
        row = cur.fetchone()
    assert row is not None
    ddl = str(row[1])
    assert "VECTOR KEY `vx_embedding`" in ddl and "FULLTEXT KEY" in ddl
    assert "`embedding` vector(256)" in ddl
    assert COLLATION in ddl


def test_create_schema_is_idempotent(store: VectorStore) -> None:
    store.create_schema(m=6)
    assert store.count() == 0


def test_upsert_replaces_chunks(store: VectorStore, embedder: HashEmbedder) -> None:
    chunks = [Chunk("a.md", 0, "A", "Phở bò"), Chunk("a.md", 1, "A", "Bánh mì")]
    assert store.upsert_document("a.md", chunks, embedder.embed(["Phở bò", "Bánh mì"])) == 2
    assert store.upsert_document("a.md", chunks[:1], embedder.embed(["Phở bò"])) == 1
    assert store.count() == 1


def test_wrong_dimension_rejected(store: VectorStore) -> None:
    with pytest.raises(ValueError):
        store.upsert_document("x", [Chunk("x", 0, "X", "y")], [[0.1, 0.2]])


def test_vector_search_finds_topic(loaded: VectorStore, embedder: HashEmbedder) -> None:
    hits = loaded.vector_search(embedder.embed(["nước dùng phở bò ninh xương"])[0], 3)
    assert hits[0].doc_id == "pho.md"
    assert -1.0 <= hits[0].score <= 1.0


def test_fulltext_is_diacritic_insensitive(loaded: VectorStore) -> None:
    hits = loaded.fulltext_search("pho bo", 3)
    assert hits and hits[0].doc_id == "pho.md"
    # "pho" alone must match "phở" (ơ is a separate letter in the Vietnamese collation).
    assert loaded.fulltext_search("pho", 3)[0].doc_id == "pho.md"
    assert loaded.fulltext_search("da lat", 3)[0].doc_id == "da-lat.md"
    hits = loaded.fulltext_search("vinh ha long", 3)
    assert hits and hits[0].doc_id == "vinh-ha-long.md"


def test_hybrid_search_and_extractive_answer(loaded: VectorStore, embedder: HashEmbedder) -> None:
    searcher = HybridSearcher(loaded, embedder)
    hits = searcher.search("Đỉnh núi cao nhất Việt Nam cao bao nhiêu mét?", k=3)
    assert hits[0].doc_id == "fansipan.md"
    answer = Answerer(searcher).ask("Fansipan cao bao nhiêu mét?")
    assert "3.143" in answer.text
    assert answer.citations[0].doc_id == "fansipan.md"
