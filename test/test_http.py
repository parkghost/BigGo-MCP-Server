from ipaddress import ip_address

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from biggo_mcp_server.lib import http
from biggo_mcp_server.lib.http import BlockedAddressError, open_url


@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.0.0.1",
        "192.168.1.10",
        "169.254.169.254",
        "0.0.0.0",
        "::1",
        "fe80::1",
        "::ffff:192.168.1.10",
    ],
)
def test_private_addresses_are_not_public(address: str):
    assert not http.is_public_address(ip_address(address))


def test_internet_addresses_are_public():
    assert http.is_public_address(ip_address("8.8.8.8"))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "host", ["127.0.0.1", "localhost", "[::ffff:127.0.0.1]", "127.000.000.001", "127.1"]
)
async def test_public_only_never_connects_to_private_hosts(host: str):
    requests: list[str] = []

    async def handler(request: web.Request):
        requests.append(request.path)
        return web.Response()

    app = web.Application()
    app.router.add_get("/", handler)
    async with TestServer(app) as server:
        with pytest.raises(Exception):  # noqa: B017 the type depends on the host form
            async with open_url(
                f"http://{host}:{server.port}/", public_only=True, timeout=5
            ):
                pass

    assert requests == []


@pytest.mark.asyncio
async def test_public_only_checks_redirects(monkeypatch: pytest.MonkeyPatch):
    requests: list[str] = []

    async def redirect(request: web.Request):
        raise web.HTTPFound(f"http://127.0.0.1:{request.url.port}/private")

    async def private(request: web.Request):
        requests.append(request.path)
        return web.Response()

    # Treat 127.0.0.2 as a public address
    monkeypatch.setattr(http, "is_public_address", lambda a: str(a) == "127.0.0.2")

    app = web.Application()
    app.router.add_get("/", redirect)
    app.router.add_get("/private", private)
    async with TestServer(app, host="0.0.0.0") as server:
        with pytest.raises(BlockedAddressError):
            async with open_url(
                f"http://127.0.0.2:{server.port}/", public_only=True, timeout=5
            ):
                pass

    assert requests == []
