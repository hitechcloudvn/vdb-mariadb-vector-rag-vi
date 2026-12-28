from collections.abc import Sequence

from tests.unit.fakes import gateway_with
from vdb_rag.answer import best_sentence, build_messages
from vdb_rag.search import GatewayReranker, reciprocal_rank_fusion
from vdb_rag.store import Hit


def _hit(cid: int, content: str = "x") -> Hit:
    return Hit(cid, f"doc{cid}", 0, f"Doc {cid}", content, 0.0)


def test_rrf_prefers_items_found_by_both() -> None:
    semantic = [_hit(1), _hit(2), _hit(3)]
    lexical = [_hit(3), _hit(4)]
    fused = reciprocal_rank_fusion([semantic, lexical])
    assert [h.chunk_id for h in fused][:2] == [3, 1]
    assert fused[0].score > fused[1].score


def test_rrf_empty() -> None:
    assert reciprocal_rank_fusion([[], []]) == []


def test_gateway_reranker_reorders() -> None:
    gw = gateway_with({"/rerank": lambda _: {"results": [{"index": 1, "relevance_score": 0.8}]}})
    hits: Sequence[Hit] = [_hit(1), _hit(2)]
    assert [h.chunk_id for h in GatewayReranker(gw, "r").rerank("q", hits, 1)] == [2]


def test_best_sentence_picks_overlap_and_number() -> None:
    hits = [
        _hit(1, "Đà Lạt có khí hậu mát. Hồ Xuân Hương nằm ở trung tâm."),
        _hit(2, "Phở bò được ninh từ xương bò. Phở gà cũng phổ biến."),
    ]
    assert best_sentence("nước dùng phở bò ninh từ gì", hits) == (
        2,
        "Phở bò được ninh từ xương bò.",
    )
    assert best_sentence("zzz", hits) is None


def test_build_messages_numbers_context() -> None:
    messages = build_messages("Hỏi?", [_hit(1, "A"), _hit(2, "B")])
    assert messages[0]["role"] == "system"
    assert "[1] Doc 1\nA" in messages[1]["content"]
    assert "[2] Doc 2\nB" in messages[1]["content"]
