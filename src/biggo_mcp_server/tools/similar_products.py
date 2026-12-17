from logging import getLogger
from typing import Annotated

from mcp.server.fastmcp import Context
from pydantic import Field

from ..lib.utils import get_setting
from ..services.similar_products import SimilarProductsService
from ..types.responses import SimilarProductsToolResponse

logger = getLogger(__name__)


async def find_similar_products(
    ctx: Context,
    history_id: Annotated[
        str,
        Field(
            description="""
              Product History ID - Get from 'history_id' field in the results of other tools.
              For a product url, use 'price_history_with_url' first, the keys in 'price_history_description' are history IDs.
              """,
            examples=["tw_pmall_rakuten-nwdsl_6MONJRBOO", "tw_pec_senao-1363332"],
        ),
    ],
) -> str:
    """Find the same or similar products in other stores, for comparing prices.

    It can miss stores and can match wrong products. Also use 'product_search'
    with the model number when looking for the lowest price.
    """
    logger.info("find similar products, history_id: %s", history_id)

    service = SimilarProductsService(get_setting(ctx))
    ret = await service.find(history_id)

    return SimilarProductsToolResponse(
        current_product=ret.current, products=ret.more
    ).slim_dump()
