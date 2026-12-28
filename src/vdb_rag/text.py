"""Vietnamese-aware text utilities: normalisation, folding, sentence split, chunking."""

from __future__ import annotations

import re
import unicodedata

# Abbreviations that end with a dot but do not end a sentence.
_ABBREVIATIONS = frozenset(
    {
        "tp",
        "q",
        "p",
        "tx",
        "tt",
        "ts",
        "ths",
        "pgs",
        "gs",
        "bs",
        "ks",
        "st",
        "ng",
        "v.v",
        "vd",
        "mr",
        "dr",
    }
)
_SENTENCE_END = re.compile("[.!?\u2026]+[\"'\u201d\u2019)\\]]*\\s+")
_WORD = re.compile(r"\w+", re.UNICODE)
_SPACES = re.compile(r"[ \t\u00a0]+")


def normalize(text: str) -> str:
    """Return NFC text with unified newlines and collapsed horizontal whitespace.

    Vietnamese text copied from different sources mixes precomposed (NFC) and
    decomposed (NFD) diacritics; NFC makes equal words byte-equal.
    """
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    lines = (_SPACES.sub(" ", line).strip() for line in text.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def fold(text: str) -> str:
    """Lower-case and strip Vietnamese diacritics ("Phở Hà Nội" -> "pho ha noi")."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return stripped.replace("đ", "d")


def tokens(text: str) -> list[str]:
    """Diacritic-insensitive word tokens."""
    return _WORD.findall(fold(text))


def _is_abbreviation(before: str) -> bool:
    last = before.rsplit(maxsplit=1)[-1] if before.strip() else ""
    return last.rstrip(".").lower() in _ABBREVIATIONS


def split_sentences(text: str) -> list[str]:
    """Split Vietnamese text into sentences.

    A boundary is sentence punctuation followed by whitespace and an upper-case
    letter, digit or opening quote, unless the preceding word is a known
    abbreviation such as "TP." or "PGS.".
    """
    sentences: list[str] = []
    for paragraph in normalize(text).split("\n"):
        start = 0
        for match in _SENTENCE_END.finditer(paragraph):
            nxt = paragraph[match.end() : match.end() + 1]
            if not nxt or not (nxt.isupper() or nxt.isdigit() or nxt in "\"“'("):
                continue
            if _is_abbreviation(paragraph[start : match.start() + 1]):
                continue
            sentences.append(paragraph[start : match.end()].strip())
            start = match.end()
        tail = paragraph[start:].strip()
        if tail:
            sentences.append(tail)
    return [s for s in sentences if s]


def chunk_text(text: str, max_chars: int = 800, overlap: int = 1) -> list[str]:
    """Group whole sentences into chunks of at most ``max_chars`` characters.

    ``overlap`` sentences are repeated at the start of the next chunk to keep
    context. A single sentence longer than ``max_chars`` becomes its own chunk.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    if overlap < 0:
        raise ValueError("overlap must be >= 0")
    chunks: list[str] = []
    current: list[str] = []
    for sentence in split_sentences(text):
        candidate = " ".join([*current, sentence])
        if current and len(candidate) > max_chars:
            chunks.append(" ".join(current))
            current = current[-overlap:] if overlap else []
            if current and len(" ".join([*current, sentence])) > max_chars:
                current = []
        current.append(sentence)
    if current:
        chunks.append(" ".join(current))
    return chunks
