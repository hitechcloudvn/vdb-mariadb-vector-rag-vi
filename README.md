<p align="center"><img src="docs/presentation/images/banner-en.png" alt="Vietnamese RAG on MariaDB Vector: Search and question answering over Vietnamese documents with one MariaDB table for text and vectors"></p>

# Vietnamese RAG on MariaDB Vector

**English** · [Tiếng Việt](README.vi.md)

A starter kit for developers who build retrieval-augmented generation (RAG) over Vietnamese documents. Text, full-text index and vectors live in one MariaDB 11.8 table, so there is no separate vector database to run. Embeddings, chat and rerank use the OpenAI-compatible HiTechCloud AI gateway, or an offline embedder while you develop. Comes with a Python package, a CLI and a FastAPI demo. Python 3.10 or later.

> Independent project by HiTechCloud. Not an official product of, and not endorsed by, the MariaDB Foundation or MariaDB plc. MariaDB is a trademark of MariaDB plc / MariaDB Foundation.

**Showcase**: [features, flow, components](docs/presentation/SHOWCASE.md) · **Overview deck**: [PowerPoint](docs/presentation/vdb-mariadb-vector-rag-vi-en.pptx), [PDF](docs/presentation/vdb-mariadb-vector-rag-vi-en.pdf)

<p align="center"><img src="docs/presentation/images/features-en.png" alt="What the kit handles for you: Vietnamese text handling; One table; Hybrid search; Cited answers; Works offline; CLI, API and library"></p>

<p align="center">
<img src="docs/presentation/images/shot-docs.png" width="98%" alt="FastAPI demo: documents, search and ask, local run">
</p>

## How it works

<p align="center"><img src="docs/presentation/images/flow-en.png" alt="Ingest → Embed → Store → Search → Answer"></p>

## MariaDB version

> [!IMPORTANT]
> **MariaDB version.** MariaDB Vector needs MariaDB 11.8+. vDB MariaDB offers 11.8 LTS (as well as
> 11.4 LTS and 10.11 LTS), so create a vDB instance on 11.8 for production; for development use the
> included local MariaDB 11.8 container. Only the DSN changes between the two.

## What you get

| Piece | Details |
|---|---|
| Vietnamese text handling | NFC normalisation (mixed NFC/NFD input), diacritic folding, sentence splitting that keeps abbreviations such as `TP.`/`PGS.`, sentence-based chunks with overlap |
| Ingestion | Markdown, plain text, PDF (optional extra `[pdf]`) |
| Storage | One InnoDB table: `VECTOR(n)` column, `VECTOR INDEX (embedding) M=8 DISTANCE=cosine`, `FULLTEXT (title, content)`, collation `utf8mb4_uca1400_ai_ci` |
| Retrieval | Hybrid: vector nearest neighbours + FULLTEXT (diacritic-insensitive: `pho bo` finds `phở bò`), fused with Reciprocal Rank Fusion, optional `/rerank` |
| Answers | Numbered citations `[1]`; with a chat model via the gateway, or an extractive offline answer |
| Embedders | `HiTechCloudEmbedder` (gateway `/embeddings`) and deterministic `HashEmbedder` for tests/offline |
| Interfaces | Python package, `vdb-rag` CLI, FastAPI demo |

## Quick start (offline, 5 minutes)

Requirements: Python 3.10+, Docker with Compose.

```bash
git clone https://github.com/hitechcloudvn/vdb-mariadb-vector-rag-vi.git
cd vdb-mariadb-vector-rag-vi
cp .env.example .env            # then edit RAG_DB_PASSWORD and the DSN password
docker compose up -d --wait     # MariaDB 11.8
python -m venv .venv && . .venv/bin/activate
pip install -e '.[pdf]'
set -a; . ./.env; set +a
export VDB_RAG_EMBEDDER=hash    # offline embedder, no API key needed
vdb-rag ingest corpus/vi
vdb-rag search "pho bo ha noi"
vdb-rag ask "Fansipan cao bao nhiêu mét?"
```

The hash embedder only measures word overlap. For real semantic search switch to the gateway.

## Using the HiTechCloud AI gateway

The gateway is OpenAI-compatible and currently in rollout. Create a key at
<https://ai-hub.hitechcloud.vn> (docs: <https://developers.hitechcloud.vn/ai-hub>).
Model names are **not** hard-coded. List them and pick one:

```bash
export HITECHCLOUD_AI_KEY=...          # never commit it
vdb-rag models                          # GET /models
export HITECHCLOUD_AI_EMBED_MODEL=<embedding model id>
export HITECHCLOUD_AI_CHAT_MODEL=<chat model id>
export HITECHCLOUD_AI_RERANK_MODEL=<rerank model id>   # optional
export VDB_RAG_EMBEDDER=hitechcloud
export VDB_RAG_TABLE=rag_chunks_gateway  # the vector width depends on the model
vdb-rag ingest corpus/vi
vdb-rag ask "Nước dùng phở bò được nấu như thế nào?"
```

| Variable | Meaning |
|---|---|
| `VDB_RAG_DSN` | `mariadb://user:password@host:3306/db?ssl_ca=/path/ca.pem` (TLS verification on when `ssl_ca` is set) |
| `VDB_RAG_TABLE` | table name (default `rag_chunks`) |
| `VDB_RAG_EMBEDDER` | `hitechcloud` (default) or `hash` |
| `HITECHCLOUD_AI_URL` | default `https://ai-hub.hitechcloud.vn/gateway/v1` |
| `HITECHCLOUD_AI_KEY` | API key |
| `HITECHCLOUD_AI_EMBED_MODEL` / `_CHAT_MODEL` / `_RERANK_MODEL` | model ids from `/models` |
| `HITECHCLOUD_AI_EMBED_DIM` | optional; otherwise one probe request detects the dimension |

For other languages there is also the official SDK: <https://github.com/hitechcloudvn/hitechcloud-ai-sdk>.

## FastAPI demo

```bash
vdb-rag serve --port 8000
curl -X POST localhost:8000/documents -H 'content-type: application/json' \
  -d '{"doc_id":"bun-cha.md","title":"Bún chả","text":"Bún chả là món ăn của Hà Nội."}'
curl 'localhost:8000/search?q=bun%20cha'
curl -X POST localhost:8000/ask -H 'content-type: application/json' -d '{"question":"Bún chả là món của đâu?"}'
```

Interactive docs at `http://localhost:8000/docs`.

## Library use

```python
from vdb_rag.db import connect
from vdb_rag.embedders import HashEmbedder
from vdb_rag.ingest import ingest, iter_documents
from vdb_rag.search import HybridSearcher
from vdb_rag.store import VectorStore
from pathlib import Path

emb = HashEmbedder(384)
store = VectorStore(connect("mariadb://rag:...@127.0.0.1:3306/rag"), emb.dimensions)
store.create_schema()
ingest(store, emb, iter_documents([Path("corpus/vi")]))
for hit in HybridSearcher(store, emb).search("vịnh Hạ Long", k=3):
    print(hit.score, hit.doc_id, hit.content[:80])
```

## How it works

```sql
CREATE TABLE rag_chunks (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  doc_id VARCHAR(255) NOT NULL, chunk_no INT UNSIGNED NOT NULL,
  title VARCHAR(500) NOT NULL, content TEXT NOT NULL,
  embedding VECTOR(384) NOT NULL,
  UNIQUE KEY uq_doc_chunk (doc_id, chunk_no),
  FULLTEXT KEY ft_text (title, content),
  VECTOR INDEX vx_embedding (embedding) M=8 DISTANCE=cosine
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_uca1400_ai_ci;

-- nearest neighbours (served by the vector index)
SELECT doc_id, content FROM rag_chunks
ORDER BY VEC_DISTANCE_COSINE(embedding, VEC_FromText('[...]')) LIMIT 20;
```

Notes:

* **Short Vietnamese words.** InnoDB FULLTEXT ignores words shorter than `innodb_ft_min_token_size`
  (default 3), which drops syllables like `bò`, `Hà`. The compose file sets it to 2. On a managed
  server ask for this setting or rely on the vector side of the hybrid search.
* **Diacritics.** `utf8mb4_uca1400_ai_ci` (accent- and case-insensitive) lets `pho bo` match `phở bò`
  and `da lat` match `Đà Lạt`. The Vietnamese collation `utf8mb4_uca1400_vietnamese_ai_ci` would not:
  it ignores only tone marks and treats `ă â đ ê ô ơ ư` as separate letters (right for sorting
  names, wrong for mark-free search).
* **Dimensions.** A table is created for one vector width; use a separate `VDB_RAG_TABLE` per embedding model.

## Development

[![CI](https://github.com/hitechcloudvn/vdb-mariadb-vector-rag-vi/actions/workflows/ci.yml/badge.svg)](https://github.com/hitechcloudvn/vdb-mariadb-vector-rag-vi/actions/workflows/ci.yml)

```bash
pip install -e '.[dev]'
ruff check . && ruff format --check . && mypy
pytest -m "not integration"                    # unit tests
export VDB_RAG_TEST_DSN=mariadb://rag:<password>@127.0.0.1:3306/rag
pytest -m integration                          # needs MariaDB 11.8 with --innodb-ft-min-token-size=2
```

CI runs lint, type checks, unit tests and integration tests against `mariadb:11.8`.

## Related

* vDB MariaDB (managed MariaDB by HiTechCloud): <https://hitechcloud.vn/en/vdb-mariadb/>; see current prices on the product page; order in the customer portal <https://my.hitechcloud.vn>.
* Official MariaDB AI plugins and MCP server: <https://github.com/mariadb/ai-plugins>.

## License

Apache-2.0, see [LICENSE](LICENSE). The sample corpus in `corpus/` is original text written for this project.

## Project documents

[License](LICENSE) · [Security policy](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Support](SUPPORT.md) · [Changelog](CHANGELOG.md)
