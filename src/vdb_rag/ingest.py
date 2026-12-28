"""Load Markdown/TXT (and optionally PDF) files, chunk them and store embeddings."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from vdb_rag.embedders import Embedder
from vdb_rag.store import Chunk, VectorStore
from vdb_rag.text import chunk_text, normalize

TEXT_SUFFIXES = {".md", ".markdown", ".txt"}
_MD_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*)$", re.MULTILINE)
_MD_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
_MD_MARKS = re.compile(r"(\*\*|__|`|^\s{0,3}#{1,6}\s+|^\s*[-*+]\s+|^\s*>\s?)", re.MULTILINE)


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    text: str


def markdown_to_text(markdown: str) -> str:
    """Drop the most common Markdown markup while keeping the words."""
    return _MD_MARKS.sub("", _MD_LINK.sub(r"\1", markdown))


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - depends on the optional extra
        raise RuntimeError(
            "PDF support needs: pip install 'vdb-mariadb-vector-rag-vi[pdf]'"
        ) from exc
    return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)


def load_document(path: Path, root: Path | None = None) -> Document:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        raw = _read_pdf(path)
    elif suffix in TEXT_SUFFIXES:
        raw = path.read_text(encoding="utf-8")
    else:
        raise ValueError(f"unsupported file type: {path}")
    heading = _MD_HEADING.search(raw) if suffix != ".pdf" else None
    title = normalize(heading.group(1)) if heading else path.stem.replace("-", " ")
    text = markdown_to_text(raw) if suffix in {".md", ".markdown"} else raw
    doc_id = path.relative_to(root).as_posix() if root else path.name
    return Document(doc_id=doc_id, title=title, text=normalize(text))


def iter_documents(paths: Iterable[Path]) -> Iterator[Document]:
    """Yield documents from files and (recursively) directories."""
    for path in paths:
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_file() and child.suffix.lower() in TEXT_SUFFIXES | {".pdf"}:
                    yield load_document(child, path)
        else:
            yield load_document(path)


def ingest(
    store: VectorStore, embedder: Embedder, documents: Iterable[Document], max_chars: int = 800
) -> int:
    """Chunk, embed and upsert documents. Returns the number of stored chunks."""
    total = 0
    for doc in documents:
        pieces = chunk_text(doc.text, max_chars=max_chars)
        chunks = [Chunk(doc.doc_id, i, doc.title, piece) for i, piece in enumerate(pieces)]
        if not chunks:
            continue
        # Prefix the title so short chunks keep their topic in the embedding.
        vectors = embedder.embed([f"{doc.title}. {c.content}" for c in chunks])
        total += store.upsert_document(doc.doc_id, chunks, vectors)
    return total
