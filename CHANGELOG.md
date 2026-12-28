# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-29

### Added
- Vietnamese text utilities: NFC normalisation, diacritic folding, sentence splitting with abbreviation handling, sentence-based chunking.
- `HiTechCloudEmbedder` (OpenAI-compatible HiTechCloud AI gateway, models from environment) and deterministic offline `HashEmbedder`.
- MariaDB Vector store: `VECTOR(n)` column, `VECTOR INDEX ... DISTANCE=cosine`, FULLTEXT index with `utf8mb4_uca1400_vietnamese_ai_ci`.
- Hybrid search (vector + FULLTEXT, Reciprocal Rank Fusion) with optional gateway rerank.
- Answers with numbered citations (gateway chat model, or extractive offline mode).
- `vdb-rag` CLI, FastAPI demo, Vietnamese sample corpus, `compose.yaml` with MariaDB 11.8.
