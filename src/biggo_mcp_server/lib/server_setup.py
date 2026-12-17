from logging import getLogger

from ..tools.image_search import image_search
from ..tools.price_history import (
    price_history_with_history_id,
    price_history_with_url,
)
from ..tools.product_search import product_search
from ..tools.similar_products import find_similar_products
from .log import setup_logging
from ..types.setting import BigGoMCPSetting
from .server import BigGoMCPServer

logger = getLogger(__name__)


async def create_server(setting: BigGoMCPSetting) -> BigGoMCPServer:
    server = BigGoMCPServer(setting)
    setup_logging(setting.log_level)

    # Product Search
    server.add_tool(product_search)
    server.add_tool(image_search)
    server.add_tool(find_similar_products)

    # Price History
    server.add_tool(price_history_with_history_id)
    server.add_tool(price_history_with_url)

    return server
