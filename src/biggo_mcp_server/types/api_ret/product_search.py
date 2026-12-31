from __future__ import annotations

from typing import Any, List

from pydantic import BaseModel, Field, model_validator
from typing_extensions import Self

from ..setting import Domains


class Multiple(BaseModel):
    min_price: float = 0
    max_price: float = 0
    model_id: str = ""
    title: str = ""
    current_price: float = 0


class Store(BaseModel):
    # image: str
    # link: str
    name: str = ""
    discount_info: str = ""
    rate_desc: str | None = ""
    is_cashback: bool = False


class Shop(BaseModel):
    name: str = ""
    username: str = ""
    uid: str = ""
    location: str = ""
    # seller_credit: int | None = None


class ListItem(BaseModel):
    nindex: str = ""
    oid: str = ""
    # subscribe_id: Any
    history_id: str = ""
    # Set for products with variants, 'history_id' is only about one of them
    all_variants_history_id: str | None = None
    item_id: str = ""
    is_ad: bool = False
    # is_group: bool
    is_offline: bool = False
    is_notfound: bool = False
    is_expired: bool = False
    # is_adult: bool
    is_multiple_product: bool = False
    # is_subscribe: bool
    title: str = ""

    # Input only, see 'set_product_urls'
    purl: str | None = None
    affurl: str | None = None

    url: str = ""
    # BigGo redirect to the store page, needed to get cashback
    cashback_url: str = ""

    image: str = ""
    # gallery_count: int
    # origin_image: str
    cata: List[Any] = Field(default_factory=list)
    symbol: str = ""
    currency: str = ""
    multiple: Multiple = Field(default_factory=Multiple)
    price: float = 0
    price_range_min: Any | None = None
    price_range_max: Any | None = None
    count_result_store: Any | None = None
    count_result_product: Any | None = None
    store: Store = Field(default_factory=Store)
    has_shop: bool | None = None
    shop: Shop = Field(default_factory=Shop)
    price_diff_real: float = 0
    product_nindex_price: List[Any] = Field(default_factory=list)
    # subscribe_tags: List
    # subscribe_time: Any

    @model_validator(mode="after")
    def _add_all_variants_history_id(self) -> Self:
        if self.is_multiple_product and self.nindex and self.oid:
            self.all_variants_history_id = f"{self.nindex}-{self.oid}"
        return self


class BiggoCItem(BaseModel):
    key: str = ""
    value: str = ""
    time: int | None = None


class ProductSearchAPIRet(BaseModel):
    # result: bool
    # total: int
    # total_page: int
    # pure_total: int
    # ec_count: int
    # mall_count: int
    # bid_count: int
    # size: int
    # took: int
    # is_shop: bool
    # is_suggest_query: bool
    # is_ypa: bool
    # is_adsense: bool
    # q_suggest: str
    # arr_suggest: List[str]
    # offline_count: int
    # spam_count: int
    # promo: List
    # filter: Dict[str, Any]
    # top_ad_count: int
    # group: Any
    # recommend_group: List
    list: List[ListItem] = Field(default_factory=list)
    # biggo_c: List[BiggoCItem]
    low_price: float = 0
    high_price: float = 0

    def set_product_urls(self, domain: Domains):
        """Link to the store page, and to the BigGo redirect only for cashback"""
        for product in self.list:
            redirect = (
                f"https://{domain.value}{product.affurl}" if product.affurl else ""
            )
            product.url = product.purl or redirect
            if product.store.is_cashback and redirect != product.url:
                product.cashback_url = redirect
            product.purl = None
            product.affurl = None

    def get_all_urls(self) -> set[str]:
        product_urls = {
            url for product in self.list for url in (product.url, product.cashback_url)
        }
        image_urls = {product.image for product in self.list}
        return (product_urls | image_urls) - {""}

    def replace_urls(self, url_map: dict[str, str]):
        """Replace urls in the list with the new urls

        Args:
            url_map (dict[str, str]): The map of old urls to new urls
        """
        for product in self.list:
            if product.url in url_map:
                product.url = url_map[product.url]
            if product.cashback_url in url_map:
                product.cashback_url = url_map[product.cashback_url]
            if product.image in url_map:
                product.image = url_map[product.image]
