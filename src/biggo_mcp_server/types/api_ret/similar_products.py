from typing import Any

from pydantic import BaseModel, Field, model_validator


class SimilarStore(BaseModel):
    name: str = ""
    discount_info: str = ""
    is_cashback: bool = False
    rate_desc: str = ""


class SimilarProduct(BaseModel):
    nindex: str
    oid: str = Field(validation_alias="id")
    history_id: str = ""
    # "same" or "similar"
    match: str = ""
    title: str = ""
    price: float = 0
    symbol: str = ""
    currency: str = ""
    url: str = ""
    image: str = ""
    store: SimilarStore = Field(default_factory=SimilarStore)

    @model_validator(mode="before")
    @classmethod
    def _add_history_id(cls, data: Any) -> Any:
        if isinstance(data, dict) and "nindex" in data and "id" in data:
            return {**data, "history_id": f"{data['nindex']}-{data['id']}"}
        return data


class CurrentProduct(BaseModel):
    title: str = ""
    price: float = 0
    symbol: str = ""
    currency: str = ""


class SimilarProductsAPIRet(BaseModel):
    found: bool = False
    current: CurrentProduct | None = None
    more: list[SimilarProduct] = Field(default_factory=list)

    def keep_best(self, limit: int):
        """Put the same products first and drop the rest after the limit"""
        self.more = sorted(self.more, key=lambda p: p.match != "same")[:limit]

    def get_all_urls(self) -> set[str]:
        return {url for p in self.more for url in (p.url, p.image)} - {""}

    def replace_urls(self, url_map: dict[str, str]):
        for product in self.more:
            product.url = url_map.get(product.url, product.url)
            product.image = url_map.get(product.image, product.image)
