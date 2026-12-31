from typing import Any

from biggo_mcp_server.types.api_ret.product_search import ListItem, ProductSearchAPIRet
from biggo_mcp_server.types.setting import Domains


STORE_URL = "https://shopee.tw/product/1/2"
REDIRECT = "https://biggo.com.tw/r/some-link"


def _resolved(**item: Any) -> ListItem:
    data = ProductSearchAPIRet.model_validate({"list": [{"oid": "123", **item}]})
    data.set_product_urls(Domains.TW)
    return data.list[0]


def test_link_goes_to_the_store():
    item = _resolved(purl=STORE_URL, affurl="/r/some-link")

    assert item.url == STORE_URL
    assert item.cashback_url == ""


def test_cashback_link_is_kept_for_cashback_stores():
    item = _resolved(purl=STORE_URL, affurl="/r/some-link", store={"is_cashback": True})

    assert item.url == STORE_URL
    assert item.cashback_url == REDIRECT


def test_redirect_is_used_without_a_store_url():
    assert _resolved(purl=None, affurl="/r/some-link").url == REDIRECT


def test_product_without_any_link_has_no_broken_link():
    assert _resolved(purl=None, affurl=None, store={"is_cashback": True}).url == ""


def test_cashback_link_is_shortened_too():
    data = ProductSearchAPIRet(list=[ListItem(url=STORE_URL, cashback_url=REDIRECT)])
    assert REDIRECT in data.get_all_urls()

    data.replace_urls({REDIRECT: "https://s.example/a"})
    assert data.list[0].cashback_url == "https://s.example/a"
