from typing import Any

import pytest

from tests.unit.fakes import gateway_with
from vdb_rag.gateway import GatewayError


def test_models_sorted() -> None:
    gw = gateway_with({"/models": lambda _: {"data": [{"id": "b"}, {"id": "a"}]}})
    assert gw.models() == ["a", "b"]


def test_embeddings_are_reordered_by_index() -> None:
    def handler(_: dict[str, Any]) -> dict[str, Any]:
        return {"data": [{"index": 1, "embedding": [2]}, {"index": 0, "embedding": [1]}]}

    gw = gateway_with({"/embeddings": handler})
    assert gw.embeddings("m", ["x", "y"]) == [[1.0], [2.0]]


def test_embeddings_count_mismatch_raises() -> None:
    gw = gateway_with({"/embeddings": lambda _: {"data": []}})
    with pytest.raises(GatewayError):
        gw.embeddings("m", ["x"])


def test_chat_sends_messages_and_reads_content() -> None:
    seen: dict[str, Any] = {}

    def handler(payload: dict[str, Any]) -> dict[str, Any]:
        seen.update(payload)
        return {"choices": [{"message": {"content": " Xin chào [1] "}}]}

    gw = gateway_with({"/chat/completions": handler})
    assert gw.chat("chat-m", [{"role": "user", "content": "hi"}]) == "Xin chào [1]"
    assert seen["model"] == "chat-m"


def test_chat_bad_payload_raises() -> None:
    gw = gateway_with({"/chat/completions": lambda _: {"choices": []}})
    with pytest.raises(GatewayError):
        gw.chat("m", [])


def test_rerank_parses_results() -> None:
    def handler(payload: dict[str, Any]) -> dict[str, Any]:
        assert payload["top_n"] == 2
        return {
            "results": [{"index": 1, "relevance_score": 0.9}, {"index": 0, "relevance_score": 0.1}]
        }

    gw = gateway_with({"/rerank": handler})
    assert gw.rerank("r", "q", ["a", "b"], 2) == [(1, 0.9), (0, 0.1)]


def test_http_error_is_wrapped() -> None:
    gw = gateway_with({"/models": lambda _: {"error": "denied"}}, status=401)
    with pytest.raises(GatewayError, match="401"):
        gw.models()
