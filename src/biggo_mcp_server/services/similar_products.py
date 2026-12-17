from logging import getLogger

from aiohttp import ClientSession

from ..lib.utils import (
    SHOPEE_COUNTERPART,
    generate_short_url,
    get_nindex_oid,
    resolve_product_url,
)
from ..types.api_ret.similar_products import SimilarProductsAPIRet
from ..types.setting import BigGoMCPSetting

logger = getLogger(__name__)

MAX_PRODUCTS = 40


class SimilarProductsService:
    def __init__(self, setting: BigGoMCPSetting):
        self._setting = setting

    async def _get_similar(self, nindex: str, oid: str) -> SimilarProductsAPIRet:
        url = "https://extension.biggo.com/api/mlt.php"
        params = {
            "online": "",
            "i": nindex,
            "id": oid,
            "opt": "exclude_self,dedupe,current,match",
        }
        async with ClientSession() as session:
            async with session.get(url, params=params) as resp:
                if resp.status >= 400:
                    err_msg = f"similar products api error: {await resp.text()}"
                    logger.error(err_msg)
                    raise ValueError(err_msg)

                return SimilarProductsAPIRet.model_validate(await resp.json())

    async def _find_by_url(self, url: str) -> SimilarProductsAPIRet:
        product = await resolve_product_url(url, public_only=self._setting.is_remote)
        if product is None:
            raise ValueError(
                "Can't recognize this product URL, search the product name or "
                "model number with 'product_search' instead"
            )

        data = await self._get_similar(product.nindex, product.oid)
        if not data.found and product.nindex in SHOPEE_COUNTERPART:
            data = await self._get_similar(
                SHOPEE_COUNTERPART[product.nindex], product.oid
            )
        return data

    async def _find_by_history_id(self, history_id: str) -> SimilarProductsAPIRet:
        if "-" not in history_id:
            raise ValueError(f"Invalid history_id: {history_id}")

        item = get_nindex_oid(history_id)
        oid = item.oid
        data = await self._get_similar(item.nindex, oid)

        # The history id of a product variant is <nindex>-<oid>-<variant>, and this
        # api only knows <oid>. Both can contain "-", so drop one part at a time.
        while not data.found and "-" in oid:
            oid = oid.rsplit("-", 1)[0]
            data = await self._get_similar(item.nindex, oid)

        return data

    async def find(self, product: str) -> SimilarProductsAPIRet:
        """
        Arguments:
        - product: product url or history id
        """
        if product.lower().startswith(("http://", "https://")):
            data = await self._find_by_url(product)
        else:
            data = await self._find_by_history_id(product)

        data.keep_best(MAX_PRODUCTS)

        if self._setting.short_url_endpoint is not None and data.more:
            url_map = await generate_short_url(
                list(data.get_all_urls()), self._setting.short_url_endpoint
            )
            data.replace_urls(url_map)

        return data
