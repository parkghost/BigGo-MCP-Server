from dataclasses import dataclass
from logging import getLogger
from typing import Any, Literal

from aiohttp import ClientSession

from ..lib.access_token import get_access_token_from_setting
from ..lib.utils import (
    SHOPEE_COUNTERPART,
    generate_short_url,
    get_nindex_oid,
    is_url_available,
    resolve_product_url,
)
from ..types.api_ret.price_history import PriceHistoryAPIRet
from ..types.setting import BigGoMCPSetting

logger = getLogger(__name__)

DAYS = Literal["90", "180", "365", "730"] | Any


@dataclass(slots=True)
class PriceHistoryRet:
    description: PriceHistoryAPIRet
    graph_link: str | None


class PriceHistoryService:
    def __init__(self, setting: BigGoMCPSetting):
        self._setting = setting

    def _get_history_id(self, nindex: str, pid: str) -> str:
        return f"{nindex}-{pid}"

    def graph_link(self, history_id: str) -> str:
        item_info = get_nindex_oid(history_id)
        return f"https://imbot.biggo.dev/chart?nindex={item_info.nindex}&oid={item_info.oid}&lang={self._setting.graph_language.value}"

    async def _get_price_history(
        self, history_id: str, days: int
    ) -> PriceHistoryAPIRet | None:
        # Don't use the old 'product_price_history.php', it responds with made-up data
        url = "https://extension.biggo.com/api/product_price_history-v2"
        body = {"item": [history_id], "days": days}
        access_token = await get_access_token_from_setting(self._setting)
        headers = {"Authorization": f"Bearer {access_token}"}

        logger.debug("call price history, body: %s", body)

        async with ClientSession() as session:
            async with session.post(url=url, json=body, headers=headers) as resp:
                if resp.status >= 400:
                    err_msg = f"price history api error: {await resp.text()}"
                    logger.error(err_msg)
                    raise ValueError(err_msg)

                return PriceHistoryAPIRet.from_response(await resp.json())

    async def _build_ret(
        self, history_id: str, description: PriceHistoryAPIRet
    ) -> PriceHistoryRet:
        # The chart api has no chart for some products that do have price history
        graph_link: str | None = self.graph_link(history_id)
        if not await is_url_available(graph_link):
            graph_link = None

        # replace urls with short urls
        if self._setting.short_url_endpoint is not None:
            all_urls = description.get_all_urls()
            if graph_link is not None:
                all_urls.add(graph_link)
            if all_urls:
                url_map = await generate_short_url(
                    list(all_urls), self._setting.short_url_endpoint
                )
                description.replace_urls(url_map)
                if graph_link is not None:
                    graph_link = url_map.get(graph_link, graph_link)

        return PriceHistoryRet(description=description, graph_link=graph_link)

    async def history_with_history_id(
        self,
        history_id: str,
        days: DAYS,
    ) -> PriceHistoryRet | None:
        description = await self._get_price_history(history_id, int(days))
        if description is None:
            return None

        return await self._build_ret(history_id, description)

    async def history_with_url(self, url: str, days: DAYS) -> PriceHistoryRet | None:
        product = await resolve_product_url(url, public_only=self._setting.is_remote)
        if product is None:
            return None

        history_id = self._get_history_id(nindex=product.nindex, pid=product.oid)
        resp = await self._get_price_history(history_id=history_id, days=int(days))

        if resp is None and product.nindex in SHOPEE_COUNTERPART:
            history_id = self._get_history_id(
                nindex=SHOPEE_COUNTERPART[product.nindex], pid=product.oid
            )
            resp = await self._get_price_history(history_id=history_id, days=int(days))

        if resp is None:
            return None

        for item in resp.root.values():
            if item.url is None:
                item.url = product.url

        return await self._build_ret(history_id, resp)
