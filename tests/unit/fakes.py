"""Test doubles for the HiTechCloud gateway."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

import httpx

from vdb_rag.gateway import GatewaySettings, HiTechCloudGateway

Handler = Callable[[dict[str, Any]], Any]


def gateway_with(routes: Mapping[str, Handler], status: int = 200) -> HiTechCloudGateway:
    def transport(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer test-key"
        path = request.url.path.removeprefix("/gateway/v1")
        payload = json.loads(request.content) if request.content else {}
        if path not in routes:
            return httpx.Response(404, json={"error": "not found"})
        return httpx.Response(status, json=routes[path](payload))

    settings = GatewaySettings(
        base_url="https://ai-hub.hitechcloud.vn/gateway/v1", api_key="test-key"
    )
    return HiTechCloudGateway(settings, httpx.Client(transport=httpx.MockTransport(transport)))
