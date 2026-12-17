import re
import socket
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from ipaddress import IPv4Address, IPv6Address, ip_address
from typing import Any

from aiohttp import ClientResponse, ClientSession, ClientTimeout, TCPConnector
from aiohttp.resolver import ThreadedResolver
from yarl import URL

MAX_REDIRECTS = 10


class BlockedAddressError(ValueError):
    def __init__(self, host: str):
        super().__init__(f"Not a public address: {host}")


def is_public_address(address: IPv4Address | IPv6Address) -> bool:
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return address.is_global and not address.is_multicast


class _PublicResolver(ThreadedResolver):
    """Checks the addresses that are really connected to, so DNS can't change between"""

    async def resolve(
        self, host: str, port: int = 0, family: Any = socket.AF_INET
    ) -> list[Any]:
        results = await super().resolve(host, port, family)
        for result in results:
            if not is_public_address(ip_address(result["host"])):
                raise BlockedAddressError(host)
        return results


def _check_url(url: URL):
    """Check what the resolver never sees: the scheme and literal addresses"""
    host = url.host or ""
    if url.scheme not in ("http", "https") or not host:
        raise BlockedAddressError(host)

    try:
        address = ip_address(host)
    except ValueError:
        # Not a name either, for example 127.000.000.001
        if ":" in host or re.fullmatch(r"[\d.]+", host):
            raise BlockedAddressError(host) from None
        return

    if not is_public_address(address):
        raise BlockedAddressError(host)


@asynccontextmanager
async def open_url(
    url: str, *, public_only: bool, timeout: float
) -> AsyncIterator[ClientResponse]:
    """GET a url given by the user and follow redirects

    Args:
        public_only: Refuse to connect to private networks. Required when the user
            may be on another machine, or they could reach our network.
    """
    client_timeout = ClientTimeout(total=timeout)
    if not public_only:
        async with ClientSession(timeout=client_timeout) as session:
            async with session.get(url) as resp:
                yield resp
        return

    connector = TCPConnector(resolver=_PublicResolver())
    async with ClientSession(connector=connector, timeout=client_timeout) as session:
        current = URL(url)
        for _ in range(MAX_REDIRECTS + 1):
            _check_url(current)
            async with session.get(current, allow_redirects=False) as resp:
                location = resp.headers.get("Location")
                if resp.status not in (301, 302, 303, 307, 308) or not location:
                    yield resp
                    return
                current = current.join(URL(location))

    raise ValueError("Too many redirects")
