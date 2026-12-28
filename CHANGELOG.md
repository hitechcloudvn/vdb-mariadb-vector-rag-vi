# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.1] - 2026-12-29

### Fixed
- Use `utf8mb4_uca1400_ai_ci` for the chunk table and the compose server so FULLTEXT search is truly mark-free (`pho` → `phở`, `da lat` → `Đà Lạt`). `utf8mb4_uca1400_vietnamese_ai_ci` only ignores tone marks. Existing tables keep their collation: `ALTER TABLE rag_chunks CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_uca1400_ai_ci;`

## [0.1.0] - 2026-12-29

### Added
- Vietnamese text utilities: NFC normalisation, diacritic folding, sentence splitting with abbreviation handling, sentence-based chunking.
- `HiTechCloudEmbedder` (OpenAI-compatible HiTechCloud AI gateway, models from environment) and deterministic offline `HashEmbedder`.
- MariaDB Vector store: `VECTOR(n)` column, `VECTOR INDEX ... DISTANCE=cosine`, FULLTEXT index.
- Hybrid search (vector + FULLTEXT, Reciprocal Rank Fusion) with optional gateway rerank.
- Answers with numbered citations (gateway chat model, or extractive offline mode).
- `vdb-rag` CLI, FastAPI demo, Vietnamese sample corpus, `compose.yaml` with MariaDB 11.8.
