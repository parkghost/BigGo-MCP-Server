import json

import pytest

from biggo_mcp_server.services.similar_products import SimilarProductsService
from biggo_mcp_server.types.api_ret.similar_products import SimilarProductsAPIRet
from biggo_mcp_server.types.responses import SimilarProductsToolResponse
from biggo_mcp_server.types.setting import BigGoMCPSetting


def _product(oid: str, match: str) -> dict[str, str]:
    return {"id": oid, "nindex": "tw_a", "match": match}


def test_same_products_survive_the_limit():
    ret = SimilarProductsAPIRet.model_validate(
        {"found": True, "more": [_product("1", "similar"), _product("2", "same")]}
    )
    ret.keep_best(1)

    assert [p.oid for p in ret.more] == ["2"]


def test_output_has_history_id_for_price_history_tools():
    ret = SimilarProductsAPIRet.model_validate(
        {"found": True, "more": [_product("X-1", "same")]}
    )
    output = json.loads(SimilarProductsToolResponse(products=ret.more).slim_dump())

    assert output["products"][0]["history_id"] == "tw_a-X-1"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "history_id", ["tw_a-123", "tw_a-123-45", "tw_a-123-123-45", "tw_a-123-FJ6151-006"]
)
async def test_variant_falls_back_to_its_product(
    monkeypatch: pytest.MonkeyPatch, history_id: str
):
    service = SimilarProductsService(BigGoMCPSetting())

    async def get_similar(nindex: str, oid: str):
        found = oid == "123"
        return SimilarProductsAPIRet.model_validate(
            {"found": found, "more": [_product("9", "same")] if found else []}
        )

    monkeypatch.setattr(service, "_get_similar", get_similar)

    assert (await service.find(history_id)).found
