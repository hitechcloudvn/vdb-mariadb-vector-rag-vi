import math

import pytest

from tests.unit.fakes import gateway_with
from vdb_rag.embedders import HashEmbedder, HiTechCloudEmbedder, embedder_from_env
from vdb_rag.gateway import ConfigError, GatewaySettings, HiTechCloudGateway


def _cos(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_hash_embedder_is_deterministic_and_normalised() -> None:
    emb = HashEmbedder(64)
    first, second = emb.embed(["phở bò Hà Nội", "phở bò Hà Nội"])
    assert first == second
    assert len(first) == 64
    assert math.isclose(math.sqrt(sum(x * x for x in first)), 1.0)


def test_hash_embedder_is_diacritic_insensitive_and_lexical() -> None:
    emb = HashEmbedder(256)
    pho, pho_plain, bay = emb.embed(["phở bò", "pho bo", "vịnh Hạ Long"])
    assert _cos(pho, pho_plain) == pytest.approx(1.0)
    assert _cos(pho, bay) < 0.5


def test_hash_embedder_rejects_tiny_dimensions() -> None:
    with pytest.raises(ValueError):
        HashEmbedder(4)


def test_hitechcloud_embedder_batches_and_probes_dimensions() -> None:
    calls: list[int] = []

    def handler(payload: dict[str, object]) -> dict[str, object]:
        inputs = payload["input"]
        assert isinstance(inputs, list)
        calls.append(len(inputs))
        return {"data": [{"index": i, "embedding": [3.0, 4.0]} for i in range(len(inputs))]}

    gw = gateway_with({"/embeddings": handler})
    emb = HiTechCloudEmbedder(gw, "embed-model", batch_size=2)
    assert emb.dimensions == 2
    vectors = emb.embed(["a", "b", "c"])
    assert vectors == [[0.6, 0.8]] * 3
    assert calls == [1, 2, 1]


def test_embedder_from_env_selects_kind() -> None:
    assert isinstance(embedder_from_env({"VDB_RAG_EMBEDDER": "hash"}), HashEmbedder)
    env = {
        "HITECHCLOUD_AI_KEY": "test-key",
        "HITECHCLOUD_AI_EMBED_MODEL": "some-model",
        "HITECHCLOUD_AI_EMBED_DIM": "1024",
    }
    emb = embedder_from_env(env)
    assert isinstance(emb, HiTechCloudEmbedder)
    assert emb.dimensions == 1024


@pytest.mark.parametrize(
    "env",
    [
        {},
        {"HITECHCLOUD_AI_KEY": "k"},
        {"VDB_RAG_EMBEDDER": "other"},
    ],
)
def test_embedder_from_env_reports_missing_config(env: dict[str, str]) -> None:
    with pytest.raises(ConfigError):
        embedder_from_env(env)


def test_gateway_settings_default_url() -> None:
    settings = GatewaySettings.from_env({"HITECHCLOUD_AI_KEY": "k"})
    assert settings.base_url == "https://ai-hub.hitechcloud.vn/gateway/v1"
    assert isinstance(HiTechCloudGateway(settings), HiTechCloudGateway)
