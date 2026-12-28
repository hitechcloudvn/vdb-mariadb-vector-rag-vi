"""MariaDB Vector storage: VECTOR(n) column, VECTOR INDEX and a FULLTEXT index."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from pymysql.connections import Connection

MIN_VECTOR_VERSION = (11, 7)
_TABLE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
# Root UCA 14.0.0, accent- and case-insensitive: "pho" = "phở", "dao" = "Đào".
# (utf8mb4_uca1400_vietnamese_ai_ci treats ă â đ ê ô ơ ư as separate letters and would not.)
COLLATION = "utf8mb4_uca1400_ai_ci"


class UnsupportedServerError(RuntimeError):
    """The server does not support MariaDB Vector."""


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    chunk_no: int
    title: str
    content: str


@dataclass(frozen=True)
class Hit:
    chunk_id: int
    doc_id: str
    chunk_no: int
    title: str
    content: str
    score: float


def parse_version(version: str) -> tuple[int, int]:
    match = re.match(r"(\d+)\.(\d+)", version)
    if not match:
        raise ValueError(f"cannot parse server version {version!r}")
    return int(match.group(1)), int(match.group(2))


def vector_literal(vector: Sequence[float]) -> str:
    return json.dumps([round(float(x), 7) for x in vector], separators=(",", ":"))


class VectorStore:
    """Chunks with embeddings in one InnoDB table."""

    def __init__(self, conn: Connection[Any], dimensions: int, table: str = "rag_chunks") -> None:
        if not _TABLE_NAME.match(table):
            raise ValueError(f"invalid table name {table!r}")
        if dimensions <= 0:
            raise ValueError("dimensions must be positive")
        self.conn = conn
        self.dimensions = dimensions
        self.table = table

    def check_server(self) -> str:
        """Return the server version or raise if MariaDB Vector is unavailable."""
        with self.conn.cursor() as cur:
            cur.execute("SELECT VERSION()")
            row = cur.fetchone()
        version = str(row[0]) if row else ""
        if "mariadb" not in version.lower() or parse_version(version) < MIN_VECTOR_VERSION:
            raise UnsupportedServerError(
                f"server {version!r} has no MariaDB Vector; use MariaDB 11.8 LTS "
                "(local: compose.yaml; managed: a vDB MariaDB 11.8 LTS instance)."
            )
        return version

    def create_schema(self, m: int = 8) -> None:
        """Create the chunk table (idempotent). ``m`` is the HNSW graph degree (3..200)."""
        if not 3 <= m <= 200:
            raise ValueError("m must be between 3 and 200")
        self.check_server()
        ddl = f"""
            CREATE TABLE IF NOT EXISTS `{self.table}` (
              id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
              doc_id VARCHAR(255) NOT NULL,
              chunk_no INT UNSIGNED NOT NULL,
              title VARCHAR(500) NOT NULL,
              content TEXT NOT NULL,
              embedding VECTOR({self.dimensions}) NOT NULL,
              UNIQUE KEY uq_doc_chunk (doc_id, chunk_no),
              FULLTEXT KEY ft_text (title, content),
              VECTOR INDEX vx_embedding (embedding) M={m} DISTANCE=cosine
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE={COLLATION}
        """
        with self.conn.cursor() as cur:
            cur.execute(ddl)
        self.conn.commit()

    def upsert_document(
        self, doc_id: str, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]
    ) -> int:
        """Replace all chunks of ``doc_id`` in one transaction."""
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings differ in length")
        rows = []
        for chunk, vector in zip(chunks, embeddings, strict=True):
            if len(vector) != self.dimensions:
                raise ValueError(f"embedding has {len(vector)} dims, table has {self.dimensions}")
            rows.append(
                (chunk.doc_id, chunk.chunk_no, chunk.title, chunk.content, vector_literal(vector))
            )
        try:
            with self.conn.cursor() as cur:
                cur.execute(f"DELETE FROM `{self.table}` WHERE doc_id = %s", (doc_id,))
                cur.executemany(
                    f"INSERT INTO `{self.table}` (doc_id, chunk_no, title, content, embedding) "
                    "VALUES (%s, %s, %s, %s, VEC_FromText(%s))",
                    rows,
                )
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        return len(rows)

    def count(self) -> int:
        with self.conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM `{self.table}`")
            row = cur.fetchone()
        return int(row[0]) if row else 0

    def _hits(self, sql: str, params: Sequence[Any]) -> list[Hit]:
        with self.conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
        return [
            Hit(int(r[0]), str(r[1]), int(r[2]), str(r[3]), str(r[4]), float(r[5])) for r in rows
        ]

    def vector_search(self, vector: Sequence[float], k: int) -> list[Hit]:
        """Nearest chunks by cosine distance (served by the VECTOR INDEX)."""
        sql = (
            "SELECT id, doc_id, chunk_no, title, content, "
            "1 - VEC_DISTANCE_COSINE(embedding, VEC_FromText(%s)) AS score "
            f"FROM `{self.table}` "
            "ORDER BY VEC_DISTANCE_COSINE(embedding, VEC_FromText(%s)) LIMIT %s"
        )
        literal = vector_literal(vector)
        return self._hits(sql, (literal, literal, k))

    def fulltext_search(self, query: str, k: int) -> list[Hit]:
        """FULLTEXT match; the accent-insensitive collation makes "pho" match "phở"."""
        sql = (
            "SELECT id, doc_id, chunk_no, title, content, "
            "MATCH(title, content) AGAINST (%s IN NATURAL LANGUAGE MODE) AS score "
            f"FROM `{self.table}` "
            "WHERE MATCH(title, content) AGAINST (%s IN NATURAL LANGUAGE MODE) "
            "ORDER BY score DESC LIMIT %s"
        )
        return self._hits(sql, (query, query, k))
