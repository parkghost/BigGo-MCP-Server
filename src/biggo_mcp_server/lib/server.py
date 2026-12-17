import os
import signal
from asyncio import CancelledError, Event, Task, create_task
from logging import getLogger
from typing import Any

import uvicorn
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.types import ASGIApp

from ..types.setting import LOCAL_HOSTS, BigGoMCPSetting
from .bearer_auth import BearerAuthMiddleware

logger = getLogger(__name__)

INSTRUCTIONS = """
Product prices from online stores, by BigGo. Use these tools for questions about
prices, where to buy a product, comparing stores, price history and shopping
recommendations (查價、比價、歷史價格), even if the user doesn't mention BigGo.
""".strip()


class BigGoMCPServer(FastMCP):
    def __init__(self, setting: BigGoMCPSetting):
        # Without a token, websites could reach a local server with DNS rebinding.
        # With one, the host is the public name of the reverse proxy or the tunnel.
        local_hosts = [f"[{h}]" if ":" in h else h for h in LOCAL_HOSTS]
        super().__init__(
            "BigGo MCP Server",
            instructions=INSTRUCTIONS,
            # Nothing is kept between requests, clients don't notice a restart
            stateless_http=True,
            json_response=True,
            transport_security=TransportSecuritySettings(
                enable_dns_rebinding_protection=setting.access_token is None,
                allowed_hosts=[f"{h}:*" for h in local_hosts],
                allowed_origins=[f"http://{h}:*" for h in local_hosts],
            ),
        )
        self._biggo_setting = setting
        self._end_event: Event = Event()
        self._bg: list[Task[Any]] = []

    @property
    def biggo_setting(self) -> BigGoMCPSetting:
        return self._biggo_setting

    async def _run_stdio_async(self) -> None:
        logger.info("Start stdio BigGo MCP Server")
        try:
            return await self.run_stdio_async()
        except (KeyboardInterrupt, CancelledError) as ex:
            logger.warning(ex)
        except Exception:
            logger.exception("[stdio] somthing is wrong")
        finally:
            self._end_event.set()

    def web_app(self) -> ASGIApp:
        """The app for SSE or HTTP, protected when there is an access token"""
        if self.biggo_setting.server_type == "http":
            app = self.streamable_http_app()
        else:
            app = self.sse_app()

        token = self.biggo_setting.access_token
        if token is None:
            return app
        return BearerAuthMiddleware(app, token.get_secret_value())

    async def _serve(self, port: int) -> None:
        config = uvicorn.Config(
            self.web_app(),
            host=self.biggo_setting.host,
            port=port,
            log_level=self.biggo_setting.log_level.value.lower(),
        )
        await uvicorn.Server(config).serve()

    async def run_http(self) -> None:
        """Serve until stopped. Doesn't use stdin, so it can run as a service"""
        logger.info("Start HTTP BigGo MCP Server")
        await self._serve(self.biggo_setting.http_port)

    async def _run_sse_async(self) -> None:
        logger.info("Start SSE BigGo MCP Server")
        try:
            await self._serve(self.biggo_setting.sse_port)
        except (KeyboardInterrupt, CancelledError) as ex:
            logger.warning(ex)
        except Exception:
            logger.exception("[SSE] somthing is wrong")
        finally:
            self._end_event.set()

    async def start(self):
        stdio_bg = create_task(self._run_stdio_async(), name="stdio-bg")
        self._bg.append(stdio_bg)

        if self.biggo_setting.server_type == "sse":
            sse_bg = create_task(self._run_sse_async(), name="sse-bg")
            self._bg.append(sse_bg)

    async def _cleanup(self):
        for task in self._bg:
            logger.info("cancel task: %s", task.get_name())
            task.cancel()

    async def wait_finish(self):
        await self._end_event.wait()
        logger.info("Server shutting down")
        await self._cleanup()
        logger.info("Server shutdown complete")
        os.kill(os.getpid(), signal.SIGKILL)
