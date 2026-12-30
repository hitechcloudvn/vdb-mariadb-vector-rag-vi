<p align="center"><img src="images/banner-en.png" alt="Vietnamese RAG on MariaDB Vector"></p>

# Vietnamese RAG on MariaDB Vector: showcase

**English** · [Tiếng Việt](SHOWCASE.vi.md) · [Back to README](../../README.md)

Search and question answering over Vietnamese documents with one MariaDB table for text and vectors.

Download: [PowerPoint](vdb-mariadb-vector-rag-vi-en.pptx) · [PDF](vdb-mariadb-vector-rag-vi-en.pdf)

## What breaks with Vietnamese text

| Before | With this project |
| --- | --- |
| pho bo finds nothing because the text says phở bò | Mark-free full-text search combined with vector search |
| Sentences are cut at TP. and PGS. | The splitter knows common Vietnamese abbreviations |
| The answer cannot be traced to a source | Answers carry numbered citations to the document chunk |

## What the kit handles for you

<img src="images/features-en.png" alt="Vietnamese text handling; One table; Hybrid search; Cited answers; Works offline; CLI, API and library">

## Screenshots

**FastAPI demo: documents, search and ask, local run**

<img src="../../docs/presentation/images/shot-docs.png" alt="FastAPI demo: documents, search and ask, local run">

## From document to cited answer

<img src="images/flow-en.png" alt="Ingest → Embed → Store → Search → Answer">

## Inside the package

| Part | What it does |
| --- | --- |
| text.py | Normalisation, mark folding, sentence split and chunks |
| ingest.py | Reads Markdown, text and PDF files |
| embedders.py, gateway.py | Offline embedder and HiTechCloud AI gateway client |
| store.py, search.py | MariaDB table, hybrid search and rerank |
| answer.py | Prompt, citations and offline answer |
| cli.py, api.py | vdb-rag command and FastAPI demo |
| corpus/vi | Seven short Vietnamese articles for testing |

## Try it offline in a few minutes

1. Copy .env.example, change the passwords and start MariaDB 11.8
2. Set VDB_RAG_EMBEDDER=hash and ingest corpus/vi
3. Ask a question, then switch to the gateway for semantic search

```bash
cp .env.example .env           # change the passwords
docker compose up -d --wait    # MariaDB 11.8
python -m venv .venv && . .venv/bin/activate
pip install -e '.[pdf]'
set -a; . ./.env; set +a
export VDB_RAG_EMBEDDER=hash   # offline, no API key

vdb-rag ingest corpus/vi
vdb-rag search "pho bo ha noi"
vdb-rag ask "Fansipan cao bao nhiêu mét?"
vdb-rag serve --port 8000
```

## Limits you should plan for

- **MariaDB 11.8 required.** MariaDB Vector does not exist in 11.4 or 10.11. Choose 11.8 when you create a vDB service
- **The hash embedder is not semantic.** It measures shared words only. Use the gateway for real search quality
- **AI gateway is in rollout.** You need your own key and model ids. The kit does not hard-code any model
- **One table per model.** The vector width depends on the embedding model. Use another VDB_RAG_TABLE when you change it

## Deck preview

[<img src="images/deck-en.png" alt="Deck preview">](vdb-mariadb-vector-rag-vi-en.pdf)
