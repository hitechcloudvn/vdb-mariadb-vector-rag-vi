from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from vdb_rag.api import app

pytestmark = pytest.mark.integration


@pytest.fixture
def client(dsn: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    table = f"api_{uuid.uuid4().hex[:10]}"
    monkeypatch.setenv("VDB_RAG_DSN", dsn)
    monkeypatch.setenv("VDB_RAG_EMBEDDER", "hash")
    monkeypatch.setenv("VDB_RAG_TABLE", table)
    monkeypatch.delenv("HITECHCLOUD_AI_KEY", raising=False)
    with TestClient(app) as test_client:
        yield test_client
    from vdb_rag.db import connect

    conn = connect(dsn)
    with conn.cursor() as cur:
        cur.execute(f"DROP TABLE IF EXISTS `{table}`")
    conn.commit()
    conn.close()


def test_api_flow(client: TestClient) -> None:
    body = {
        "doc_id": "bun-cha.md",
        "title": "Bún chả",
        "text": "Bún chả là món ăn của Hà Nội. Thịt lợn được nướng trên than hoa.",
    }
    assert client.post("/documents", json=body).json() == {"chunks": 1}
    health = client.get("/healthz").json()
    assert health["status"] == "ok" and health["chunks"] == 1
    hits = client.get("/search", params={"q": "bun cha"}).json()
    assert hits[0]["doc_id"] == "bun-cha.md"
    answer = client.post("/ask", json={"question": "Thịt được nướng trên gì?"}).json()
    assert "than hoa" in answer["answer"]
    assert answer["citations"][0]["doc_id"] == "bun-cha.md"
