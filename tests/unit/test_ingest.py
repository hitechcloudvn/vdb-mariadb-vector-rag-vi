from pathlib import Path

import pytest

from vdb_rag.ingest import iter_documents, load_document, markdown_to_text

CORPUS = Path(__file__).resolve().parents[2] / "corpus" / "vi"


def test_markdown_to_text_strips_markup() -> None:
    md = "# Tiêu đề\n\n**Đậm** và [liên kết](https://example.com)\n- mục"
    assert markdown_to_text(md) == "Tiêu đề\n\nĐậm và liên kết\nmục"


def test_load_markdown_uses_heading_as_title() -> None:
    doc = load_document(CORPUS / "pho.md", CORPUS)
    assert doc.doc_id == "pho.md"
    assert doc.title == "Phở"
    assert "#" not in doc.text


def test_load_txt_uses_filename(tmp_path: Path) -> None:
    path = tmp_path / "ghi-chu.txt"
    path.write_text("Nội dung.", encoding="utf-8")
    doc = load_document(path)
    assert (doc.title, doc.text) == ("ghi chu", "Nội dung.")


def test_unsupported_suffix(tmp_path: Path) -> None:
    path = tmp_path / "a.docx"
    path.write_bytes(b"")
    with pytest.raises(ValueError):
        load_document(path)


def test_iter_documents_walks_corpus() -> None:
    ids = [d.doc_id for d in iter_documents([CORPUS])]
    assert "pho.md" in ids and len(ids) == 7
