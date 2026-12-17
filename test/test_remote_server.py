import pytest
from pydantic import ValidationError
from starlette.testclient import TestClient

from biggo_mcp_server.lib.server_setup import create_server
from biggo_mcp_server.types.setting import BigGoMCPSetting

TOKEN = "t" * 40
LIST_TOOLS = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
HEADERS = {"Accept": "application/json, text/event-stream"}


async def _client(**settings: str) -> TestClient:
    server = await create_server(BigGoMCPSetting(**settings))  # type: ignore[arg-type]
    return TestClient(server.web_app(), base_url="https://mcp.example.com")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "authorization",
    [None, "", "Bearer", "Bearer ", f"Bearer {TOKEN}x", f"Basic {TOKEN}", TOKEN],
)
async def test_http_rejects_requests_without_the_token(authorization: str | None):
    headers = HEADERS | ({"Authorization": authorization} if authorization else {})

    with await _client(server_type="http", access_token=TOKEN) as client:
        resp = client.post("/mcp", json=LIST_TOOLS, headers=headers)

    assert resp.status_code == 401
    assert "price_history" not in resp.text


@pytest.mark.asyncio
async def test_http_serves_tools_behind_a_public_host():
    with await _client(server_type="http", access_token=TOKEN) as client:
        resp = client.post(
            "/mcp",
            json=LIST_TOOLS,
            headers=HEADERS | {"Authorization": f"Bearer {TOKEN}"},
        )

    assert resp.status_code == 200
    names = [tool["name"] for tool in resp.json()["result"]["tools"]]
    assert "price_history_with_url" in names


@pytest.mark.asyncio
async def test_sse_uses_the_token_when_set():
    with await _client(server_type="sse", access_token=TOKEN) as client:
        assert client.get("/sse").status_code == 401
        assert client.post("/messages/").status_code == 401


@pytest.mark.parametrize(
    "settings",
    [
        {"server_type": "http"},
        {"server_type": "sse", "host": "0.0.0.0"},
        {"server_type": "http", "access_token": ""},
        {"server_type": "http", "access_token": "short"},
    ],
)
def test_exposed_server_needs_a_strong_token(
    monkeypatch: pytest.MonkeyPatch, settings: dict[str, str]
):
    monkeypatch.delenv("BIGGO_MCP_SERVER_ACCESS_TOKEN", raising=False)

    with pytest.raises(ValidationError) as error:
        BigGoMCPSetting(client_secret="DO-NOT-LOG", **settings)  # type: ignore[arg-type]

    assert "DO-NOT-LOG" not in str(error.value)


def test_local_sse_still_works_without_a_token(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("BIGGO_MCP_SERVER_ACCESS_TOKEN", raising=False)

    assert BigGoMCPSetting(server_type="sse").access_token is None
