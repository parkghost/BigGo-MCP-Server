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
    product: Annotated[
        str,
        Field(
            description="""
              Product URL, or Product History ID from 'history_id' field in the results of other tools
              """,
            examples=[
                "https://www.momoshop.com.tw/product/10704944",
                "tw_pec_momoshop-10704944",
            ],
        ),
    ],
) -> str:
    """Find the same or similar products in other stores, for comparing prices.

    Use this when the user shares a product link and wants to know if another store
    sells it cheaper (比價、別家有沒有更便宜、類似商品).

    Only covers stores in Taiwan, and all prices are in TWD, also when the product
    is from another region.

    It can miss stores and can match wrong products. Also use 'product_search'
    with the model number when looking for the lowest price.
    """
    logger.info("find similar products, product: %s", product)

    service = SimilarProductsService(get_setting(ctx))
    ret = await service.find(product)

    return SimilarProductsToolResponse(
        current_product=ret.current, products=ret.more
    ).slim_dump()
