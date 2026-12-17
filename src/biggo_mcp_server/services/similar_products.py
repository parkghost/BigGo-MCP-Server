from logging import getLogger

from aiohttp import ClientSession

from ..lib.utils import generate_short_url, get_nindex_oid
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

    async def find(self, history_id: str) -> SimilarProductsAPIRet:
        if "-" not in history_id:
            raise ValueError(f"Invalid history_id: {history_id}")

        item = get_nindex_oid(history_id)
        data = await self._get_similar(item.nindex, item.oid)

        # The history id of a product variant is <nindex>-<oid>-<variant>,
        # and this api only knows the product itself
        if not data.found and "-" in item.oid:
            data = await self._get_similar(item.nindex, item.oid.rsplit("-", 1)[0])

        data.keep_best(MAX_PRODUCTS)

        if self._setting.short_url_endpoint is not None and data.more:
            url_map = await generate_short_url(
                list(data.get_all_urls()), self._setting.short_url_endpoint
            )
            data.replace_urls(url_map)

        return data
