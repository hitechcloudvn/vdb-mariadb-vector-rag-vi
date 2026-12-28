"""Answer questions from retrieved chunks, with numbered citations."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from vdb_rag.gateway import HiTechCloudGateway
from vdb_rag.search import HybridSearcher
from vdb_rag.store import Hit
from vdb_rag.text import split_sentences, tokens

SYSTEM_PROMPT = (
    "Bạn là trợ lý trả lời dựa trên tài liệu. Chỉ dùng thông tin trong phần NGỮ CẢNH. "
    "Ghi nguồn bằng số trong ngoặc vuông, ví dụ [1]. Nếu ngữ cảnh không đủ, hãy nói rõ là "
    "không tìm thấy. Trả lời bằng ngôn ngữ của câu hỏi.\n"
    "You answer from documents only. Use only the CONTEXT, cite sources as [1], [2]. "
    "If the context is insufficient, say so. Reply in the language of the question."
)


@dataclass(frozen=True)
class Citation:
    number: int
    doc_id: str
    chunk_no: int
    title: str


@dataclass(frozen=True)
class Answer:
    text: str
    citations: list[Citation] = field(default_factory=list)


def build_messages(question: str, hits: Sequence[Hit]) -> list[dict[str, str]]:
    context = "\n\n".join(f"[{i}] {h.title}\n{h.content}" for i, h in enumerate(hits, start=1))
    user = f"NGỮ CẢNH / CONTEXT:\n{context}\n\nCÂU HỎI / QUESTION: {question}"
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def best_sentence(question: str, hits: Sequence[Hit]) -> tuple[int, str] | None:
    """Pick the sentence with the largest word overlap with the question (offline mode)."""
    wanted = set(tokens(question))
    best: tuple[int, int, str] | None = None
    for number, hit in enumerate(hits, start=1):
        for sentence in split_sentences(hit.content):
            overlap = len(wanted & set(tokens(sentence)))
            if best is None or overlap > best[0]:
                best = (overlap, number, sentence)
    if best is None or best[0] == 0:
        return None
    return best[1], best[2]


class Answerer:
    def __init__(
        self,
        searcher: HybridSearcher,
        gateway: HiTechCloudGateway | None = None,
        chat_model: str | None = None,
    ) -> None:
        self.searcher = searcher
        self.gateway = gateway
        self.chat_model = chat_model

    def ask(self, question: str, k: int = 4) -> Answer:
        hits = self.searcher.search(question, k=k)
        citations = [
            Citation(i, h.doc_id, h.chunk_no, h.title) for i, h in enumerate(hits, start=1)
        ]
        if not hits:
            return Answer("Không tìm thấy tài liệu liên quan. / No relevant documents found.")
        if self.gateway and self.chat_model:
            text = self.gateway.chat(self.chat_model, build_messages(question, hits))
            return Answer(text, citations)
        picked = best_sentence(question, hits)
        if picked is None:
            return Answer("Không tìm thấy câu trả lời trong tài liệu.", citations)
        number, sentence = picked
        return Answer(f"{sentence} [{number}]", citations)
