from logging import getLogger
from typing import Annotated

from mcp.server.fastmcp import Context
from pydantic import Field

from ..lib.utils import get_setting
from ..services.image_search import ImageSearchService
from ..types.responses import ImageSearchToolResponse

logger = getLogger(__name__)


async def image_search(
    ctx: Context,
    image: Annotated[
        str,
        Field(
            description="""
              URL or absolute local file path of a PNG, JPEG or WebP image, up to 20 MB
              """,
            examples=["https://example.com/product.jpg", "/home/user/product.jpg"],
        ),
    ],
) -> str:
    """Find products that look like the one in an image. Only covers stores in Taiwan.

    Use this when the user gives an image of a product and asks what it is, where to
    buy it or how much it costs (以圖搜尋、這是什麼、哪裡買).

    The image is uploaded to BigGo, without metadata like the GPS location. Don't use
    it with images that show personal information, and only use images that the user asked to search with.
    """
    logger.info("image search")

    service = ImageSearchService(get_setting(ctx))
    ret = await service.search(image)

    return ImageSearchToolResponse(product_search_result=ret).slim_dump()
