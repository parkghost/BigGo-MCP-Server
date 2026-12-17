from biggo_mcp_server.lib.utils import get_product_id
from biggo_mcp_server.types.api_ret.ec_list import EcListPattern
from biggo_mcp_server.types.api_ret.ninde_from_url import NindexFromUrlAPIRet


def _store(nindex: str, match: str) -> dict[str, EcListPattern]:
    return {nindex: EcListPattern(ptn="", bg_mark=nindex, match=match)}


def test_nindex_lookup_response():
    found = {"result": True, "nindex": "tw_pec_momoshop", "region": "tw"}
    assert NindexFromUrlAPIRet.model_validate(found).nindex == "tw_pec_momoshop"
    assert NindexFromUrlAPIRet.model_validate({"result": False}).nindex is None


def test_momo_product_id_from_old_and_new_url():
    stores = _store("tw_pec_momoshop", r"product\/(\d+)")
    for url in (
        "https://www.momoshop.com.tw/product/13660781",
        "https://www.momoshop.com.tw/goods/GoodsDetail.jsp?i_code=13660781",
    ):
        assert get_product_id(stores, "tw_pec_momoshop", url) == "13660781"


def test_pattern_invalid_in_python_does_not_raise():
    stores = _store("tw_ec_landtop", r"\pk=(\d+)")
    assert not get_product_id(stores, "tw_ec_landtop", "https://example.com/?pk=1")
