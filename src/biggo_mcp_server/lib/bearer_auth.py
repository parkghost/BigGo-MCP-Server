from hmac import compare_digest

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class BearerAuthMiddleware:
    """Only let requests with the configured token reach the app"""

    def __init__(self, app: ASGIApp, token: str):
        self._app = app
        self._token = token.encode()

    def _is_authorized(self, scope: Scope) -> bool:
        values = Headers(scope=scope).getlist("authorization")
        if len(values) != 1:
            return False

        scheme, _, token = values[0].partition(" ")
        return scheme.lower() == "bearer" and compare_digest(
            token.strip().encode(), self._token
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan" or (
            scope["type"] == "http" and self._is_authorized(scope)
        ):
            await self._app(scope, receive, send)
        elif scope["type"] == "http":
            response = JSONResponse(
                {"error": "invalid_token"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
        else:
            await send({"type": "websocket.close", "code": 1008})
