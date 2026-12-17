from biggo_mcp_server.types.api_ret.product_search import ListItem, ProductSearchAPIRet
from biggo_mcp_server.types.api_ret.price_history import PriceHistoryAPIRet
from biggo_mcp_server.types.responses import (
    PriceHistoryToolResponse,
    ProductSearchToolResponse,
)


def test_product_search_resp():
    resp = ProductSearchToolResponse(product_search_result=ProductSearchAPIRet(list=[]))

    assert resp.reason is not None

    resp = ProductSearchToolResponse(
        product_search_result=ProductSearchAPIRet(
            list=[
                ListItem(
                    oid="123",
                    title="test",
                    price=100,
                    affurl="/r/some-link",
                )
            ]
        )
    )
    assert resp.reason is None


def test_price_history_display_rules_are_sent():
    resp = PriceHistoryToolResponse(price_history_description=PriceHistoryAPIRet({}))

    assert "display_rules" in resp.slim_dump()


def test_ad_and_unavailable_products_are_flagged_in_output():
    item = ListItem.model_validate(
        {"oid": "1", "is_ad": True, "is_offline": True, "is_expired": True}
    )
    resp = ProductSearchToolResponse(
        product_search_result=ProductSearchAPIRet(list=[item])
    ).slim_dump()

    for flag in ("is_ad", "is_offline", "is_expired"):
        assert f'"{flag}":true' in resp
