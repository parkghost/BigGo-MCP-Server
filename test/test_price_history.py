import json
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from biggo_mcp_server.lib.utils import ProductUrl
from biggo_mcp_server.services import price_history
from biggo_mcp_server.services.price_history import PriceHistoryService
from biggo_mcp_server.types.api_ret.price_history import PriceHistoryAPIRet
from biggo_mcp_server.types.responses import PriceHistoryToolResponse
from biggo_mcp_server.types.setting import BigGoMCPSetting


def _item(nindex: str, oid: str, history: list[dict[str, int]]) -> dict[str, Any]:
    return {
        "nindex": nindex,
        "oid": oid,
        "current_price": 10 if history else 0,
        "price_history": history,
        "symbol": "$",
        "currency": "",
        "title": "",
        "nindex_name": "",
        "statistics": {},
    }


HISTORY = [{"x": 1, "y": 10}]


def test_response_without_history_is_not_a_result():
    # unknown products come back zero-filled, not as an error
    empty = {"tw_a-1": _item("tw_a", "1", [])}
    assert PriceHistoryAPIRet.from_response(empty) is None
    assert PriceHistoryAPIRet.from_response([]) is None
    assert PriceHistoryAPIRet.from_response({"result": False}) is None

    found = PriceHistoryAPIRet.from_response({"tw_a-1": _item("tw_a", "1", HISTORY)})
    assert found is not None
    assert found.root["tw_a-1"].current_price == 10


@pytest.mark.asyncio
async def test_missing_credentials_error_names_the_settings():
    service = PriceHistoryService(BigGoMCPSetting(client_id=None, client_secret=None))
    with pytest.raises(ValueError, match="BIGGO_MCP_SERVER_CLIENT_ID"):
        await service.history_with_history_id("tw_a-1", "180")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "looked_up, actual",
    [
        ("tw_bid_shopee", "tw_mall_shopeemall"),
        ("tw_mall_shopeemall", "tw_bid_shopee"),
    ],
)
async def test_shopee_falls_back_to_the_other_store(
    monkeypatch: pytest.MonkeyPatch, looked_up: str, actual: str
):
    url = "https://shopee.tw/product/1/2"

    async def resolve(url: str, public_only: bool):
        return ProductUrl(nindex=looked_up, oid="1.2", url=url)

    async def graph_unavailable(url: str):
        return False

    async def get_history(history_id: str, days: int):
        if history_id != f"{actual}-1.2":
            return None
        return PriceHistoryAPIRet.from_response(
            {history_id: _item(actual, "1.2", HISTORY)}
        )

    monkeypatch.setattr(price_history, "resolve_product_url", resolve)
    monkeypatch.setattr(price_history, "is_url_available", graph_unavailable)
    service = PriceHistoryService(BigGoMCPSetting())
    monkeypatch.setattr(service, "_get_price_history", get_history)

    ret = await service.history_with_url(url, "180")

    assert ret is not None
    item = ret.description.root[f"{actual}-1.2"]
    assert item.url == url
    # no broken image when the chart does not exist
    assert ret.graph_link is None


def test_price_changes_are_readable_and_skip_unchanged_prices():
    points = [
        {"x": 1767225600000, "y": 100},  # 2026-01-01
        {"x": 1767312000000, "y": 100},
        {"x": 1767398400000, "y": 80},  # 2026-01-03
        {"x": 1767484800000, "y": 100},  # 2026-01-04, back to an earlier price
    ]
    ret = PriceHistoryAPIRet.from_response({"tw_a-1": _item("tw_a", "1", points)})

    assert ret is not None
    assert [(c.time, c.price) for c in ret.root["tw_a-1"].price_history] == [
        ("2026-01-01T00:00Z", 100),
        ("2026-01-03T00:00Z", 80),
        ("2026-01-04T00:00Z", 100),
    ]


def test_last_record_is_kept_when_the_price_is_unchanged():
    points = [
        {"x": 1767312000000, "y": 100},  # 2026-01-02
        {"x": 1767225600000, "y": 100},  # 2026-01-01
    ]
    ret = PriceHistoryAPIRet.from_response({"tw_a-1": _item("tw_a", "1", points)})

    assert ret is not None
    assert ret.root["tw_a-1"].last_recorded_at == "2026-01-02T00:00Z"


@pytest.mark.parametrize("days, outdated", [(0, False), (20, False), (60, True)])
def test_old_prices_are_marked_as_outdated(days: int, outdated: bool):
    recorded = datetime.now(timezone.utc) - timedelta(days=days, minutes=5)
    points = [{"x": int(recorded.timestamp() * 1000), "y": 10}]
    ret = PriceHistoryAPIRet.from_response({"tw_a-1": _item("tw_a", "1", points)})

    assert ret is not None
    output = json.loads(
        PriceHistoryToolResponse(price_history_description=ret).slim_dump()
    )
    item = output["price_history_description"]["tw_a-1"]
    assert item["days_since_last_record"] == days
    assert item.get("maybe_outdated", False) is outdated


def test_variants_are_in_the_output():
    variant = {"history_id": "tw_a-1-32", "model_id": "32", "name": "32G", "price": 90}
    item = {**_item("tw_a", "1", HISTORY), "multiple_product": [variant]}
    ret = PriceHistoryAPIRet.from_response({"tw_a-1": item})

    assert ret is not None
    output = json.loads(
        PriceHistoryToolResponse(price_history_description=ret).slim_dump()
    )
    [found] = output["price_history_description"]["tw_a-1"]["multiple_product"]
    assert (found["history_id"], found["name"], found["price"]) == (
        "tw_a-1-32",
        "32G",
        90,
    )


@pytest.mark.parametrize("value", [None, False, []])
def test_product_without_variants_still_has_history(value: Any):
    item = {**_item("tw_a", "1", HISTORY), "multiple_product": value}
    assert PriceHistoryAPIRet.from_response({"tw_a-1": item}) is not None
