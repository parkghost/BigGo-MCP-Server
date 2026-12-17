"""
Just check if the tools can run without errors.
"""

from unittest.mock import MagicMock

import pytest

from biggo_mcp_server.tools.price_history import (
    price_history_with_history_id,
    price_history_with_url,
)
from biggo_mcp_server.tools.product_search import product_search
from biggo_mcp_server.tools.similar_products import find_similar_products
from biggo_mcp_server.types.setting import BigGoMCPSetting

from .helper import *


@pytest.mark.asyncio
async def test_get_history(setting: BigGoMCPSetting):
    ctx = MagicMock()
    ctx.fastmcp = MagicMock()
    ctx.fastmcp.biggo_setting = setting

    history = await price_history_with_history_id(
        ctx=ctx,
        history_id="tw_pmall_rakuten-nwdsl_6MONJRBOO",
    )

    assert isinstance(history, str)


@pytest.mark.asyncio
async def test_get_history_with_url(setting: BigGoMCPSetting):
    ctx = MagicMock()
    ctx.fastmcp = MagicMock()
    ctx.fastmcp.biggo_setting = setting

    history = await price_history_with_url(
        ctx=ctx,
        url="https://www.momoshop.com.tw/goods/GoodsDetail.jsp?i_code=13660781",
    )
    assert "tw_pec_momoshop-13660781" in history


@pytest.mark.asyncio
async def test_product_search():
    ctx = MagicMock()
    ctx.fastmcp = MagicMock()
    ctx.fastmcp.biggo_setting = BigGoMCPSetting()

    search = await product_search(
        ctx=ctx,
        query="iphone",
    )

    assert isinstance(search, str)


@pytest.mark.asyncio
async def test_unknown_product_has_no_history(setting: BigGoMCPSetting):
    """BigGo's old api makes up a price history for products that don't exist."""
    ctx = MagicMock()
    ctx.fastmcp.biggo_setting = setting

    history = await price_history_with_history_id(ctx=ctx, history_id="bogus_store-xyz")

    assert history == "No price history found"


@pytest.mark.asyncio
async def test_find_similar_products_with_url_needs_no_credentials():
    ctx = MagicMock()
    ctx.fastmcp.biggo_setting = BigGoMCPSetting(client_id=None, client_secret=None)

    similar = await find_similar_products(
        ctx=ctx, product="https://www.momoshop.com.tw/product/10704944"
    )

    assert '"current_product"' in similar
