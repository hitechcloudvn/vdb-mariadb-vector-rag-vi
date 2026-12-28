import unicodedata

import pytest

from vdb_rag.text import chunk_text, fold, normalize, split_sentences, tokens


def test_normalize_composes_nfd_to_nfc() -> None:
    nfd = unicodedata.normalize("NFD", "Phở  Hà Nội\r\n")
    assert normalize(nfd) == "Phở Hà Nội"
    assert unicodedata.is_normalized("NFC", normalize(nfd))


def test_fold_removes_diacritics_and_d_stroke() -> None:
    assert fold("Đường Phở Hà Nội") == "duong pho ha noi"
    assert tokens("Vịnh Hạ Long, 1994!") == ["vinh", "ha", "long", "1994"]


def test_split_sentences_keeps_abbreviations() -> None:
    text = "Tôi sống ở TP. Hồ Chí Minh. Trời hôm nay đẹp! Bạn có khỏe không? Có."
    assert split_sentences(text) == [
        "Tôi sống ở TP. Hồ Chí Minh.",
        "Trời hôm nay đẹp!",
        "Bạn có khỏe không?",
        "Có.",
    ]


def test_split_sentences_does_not_split_numbers_or_lowercase() -> None:
    text = "Diện tích hơn 3.300 km² sau năm 2008. ví dụ này vẫn tiếp tục."
    assert split_sentences(text) == [
        "Diện tích hơn 3.300 km² sau năm 2008. ví dụ này vẫn tiếp tục."
    ]


def test_split_sentences_handles_paragraphs_and_quotes() -> None:
    text = 'Câu một. "Câu hai" nằm trong ngoặc.\n\nĐoạn mới.'
    assert split_sentences(text) == ["Câu một.", '"Câu hai" nằm trong ngoặc.', "Đoạn mới."]


def test_chunk_text_respects_limit_and_overlap() -> None:
    sentences = [f"Câu số {i} nói về phở bò." for i in range(10)]
    chunks = chunk_text(" ".join(sentences), max_chars=60, overlap=1)
    assert all(len(c) <= 60 for c in chunks)
    assert len(chunks) > 1
    # The last sentence of a chunk starts the next one.
    assert chunks[1].startswith(chunks[0].split(". ")[-1].rstrip("."))


def test_chunk_text_long_sentence_is_kept_whole() -> None:
    long = "Rất " * 50 + "dài."
    assert chunk_text(long, max_chars=20) == [long.strip()]


@pytest.mark.parametrize(("max_chars", "overlap"), [(0, 1), (10, -1)])
def test_chunk_text_rejects_bad_arguments(max_chars: int, overlap: int) -> None:
    with pytest.raises(ValueError):
        chunk_text("abc", max_chars=max_chars, overlap=overlap)
