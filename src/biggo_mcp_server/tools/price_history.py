from logging import getLogger
from typing import Annotated

from mcp.server.fastmcp import Context
from pydantic import Field

from ..lib.utils import get_setting
from ..services.price_history import PriceHistoryService
from ..types.responses import PriceHistoryToolResponse

logger = getLogger(__name__)


async def price_history_with_history_id(
    ctx: Context,
    history_id: Annotated[
        str,
        Field(
            description="""
              Product History ID - Get from 'history_id' field in the results of other tools
              """,
            examples=["tw_pmall_rakuten-nwdsl_6MONJRBOO", "tw_pec_senao-1363332"],
        ),
    ],
) -> str:
    """Get the price history of a product for the last 180 days, with its history ID.

    Use this when the user asks if a price is good, if now is a good time to buy or
    about the lowest past price (歷史價格、歷史低價、現在買划算嗎), and the results of
    another tool already have the 'history_id' of the product. If there is neither
    an ID nor a product URL, find the product with 'product_search' first.

    Also use this to get the price of every variant (size, capacity, color) of a
    product, with 'all_variants_history_id' from the search results.
    """

    logger.info("price history with history id, history_id: %s", history_id)

    setting = get_setting(ctx)
    service = PriceHistoryService(setting)
    ret = await service.history_with_history_id(history_id=history_id, days="180")
    if ret is None:
        return "No price history found"

    return PriceHistoryToolResponse(
        price_history_description=ret.description,
        price_history_graph=f"![Price History Graph]({ret.graph_link})"
        if ret.graph_link
        else None,
    ).slim_dump()


async def price_history_with_url(
    ctx: Context,
    url: Annotated[str, Field(description="URL of the product page in the store")],
) -> str:
    """Get the price history of a product for the last 180 days, with its store URL.

    Use this when the user shares a product link, and asks if the price is good, if
    now is a good time to buy or about the lowest past price (歷史價格、歷史低價、
    現在買划算嗎).

    Not every store URL can be recognized. If nothing is found, get the 'history_id'
    with 'product_search' and use 'price_history_with_history_id'.
    """

    logger.info("price history with url, url: %s", url)

    setting = get_setting(ctx)
    service = PriceHistoryService(setting)
    ret = await service.history_with_url(url=url, days="180")
    if ret is None:
        return "No price history found"

    return PriceHistoryToolResponse(
        price_history_description=ret.description,
        price_history_graph=f"![Price History Graph]({ret.graph_link})"
        if ret.graph_link
        else None,
    ).slim_dump()
