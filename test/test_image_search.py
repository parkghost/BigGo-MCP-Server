from pathlib import Path

import pytest

from biggo_mcp_server.services.image_search import ImageSearchService
from biggo_mcp_server.types.setting import BigGoMCPSetting


@pytest.fixture(autouse=True)
def no_upload(monkeypatch: pytest.MonkeyPatch):
    """Nothing in this file may reach the network"""

    def fail(*args: object, **kwargs: object):
        raise AssertionError("must be rejected before any request")

    monkeypatch.setattr("biggo_mcp_server.services.image_search.ClientSession", fail)


@pytest.mark.asyncio
async def test_file_that_is_not_an_image_is_not_uploaded(tmp_path: Path):
    file = tmp_path / "secret.png"
    file.write_text("API_KEY=secret")

    with pytest.raises(ValueError, match="PNG, JPEG or WebP"):
        await ImageSearchService(BigGoMCPSetting()).search(str(file))


@pytest.mark.asyncio
async def test_sse_clients_cannot_read_server_files(tmp_path: Path):
    file = tmp_path / "image.png"
    file.write_bytes(b"\x89PNG\r\n\x1a\n")

    with pytest.raises(ValueError, match="SSE"):
        await ImageSearchService(BigGoMCPSetting(server_type="sse")).search(str(file))
