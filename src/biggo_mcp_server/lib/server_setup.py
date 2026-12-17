from inspect import getdoc
from logging import getLogger

from mcp.types import ToolAnnotations

from ..tools.image_search import image_search
from ..tools.price_history import (
    price_history_with_history_id,
    price_history_with_url,
)
from ..tools.product_search import product_search
from ..tools.similar_products import find_similar_products
from .log import setup_logging
from ..types.setting import REGION_NAMES, BigGoMCPSetting
from .server import BigGoMCPServer

logger = getLogger(__name__)

# Clients treat tools without the hints as if they could change or delete data
READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=True)


async def create_server(setting: BigGoMCPSetting) -> BigGoMCPServer:
    server = BigGoMCPServer(setting)
    setup_logging(setting.log_level)

    # Product Search
    region = REGION_NAMES[setting.region]
    server.add_tool(
        product_search,
        description=f"{getdoc(product_search)}\n\nCovers stores in {region}.",
        annotations=READ_ONLY,
    )
    server.add_tool(image_search, annotations=READ_ONLY)
    server.add_tool(find_similar_products, annotations=READ_ONLY)

    # Price History
    server.add_tool(price_history_with_history_id, annotations=READ_ONLY)
    server.add_tool(price_history_with_url, annotations=READ_ONLY)

    return server
