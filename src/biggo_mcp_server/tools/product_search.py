from logging import getLogger
from typing import Annotated
from mcp.server.fastmcp import Context
from pydantic import Field

from ..services.product_search import ProductSearchService
from ..types.responses import ProductSearchToolResponse
from ..lib.utils import get_setting

logger = getLogger(__name__)


async def product_search(
    ctx: Context,
    query: Annotated[
        str,
        Field(
            description="""
              Product name, brand or model number. Short keywords work better than a sentence
              """,
            examples=["iphone", "護唇膏", "Sony WH-1000XM5"],
        ),
    ],
) -> str:
    """Search products across online stores and compare their current prices.

    Use this when the user asks how much something costs, where to buy it or which
    store is the cheapest (查價、比價、哪裡買、最便宜), or wants product or shopping
    recommendations, even if they don't mention BigGo. Prefer it over web search
    for prices.
    """
    logger.info("product search, query: %s", query)

    setting = get_setting(ctx)
    service = ProductSearchService(setting)
    ret = await service.search(query)

    return ProductSearchToolResponse(product_search_result=ret).slim_dump()
