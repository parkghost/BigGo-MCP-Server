from __future__ import annotations

from typing import Any

from pydantic import BaseModel, RootModel


class Days(BaseModel):
    days: int
    max_price: float
    min_price: float
    up_times: int
    down_times: int
    last_continue_times: int
    last_increase_status: bool


class Statistics(BaseModel):
    days730: Days | None = None
    days365: Days | None = None
    days180: Days | None = None
    days90: Days | None = None
    days30: Days | None = None
    days7: Days | None = None


class PriceHistoryAttributes(BaseModel):
    symbol: str
    currency: str
    nindex: str
    oid: str
    current_price: float
    # datetime_format: str
    # price_history: List[PriceHistoryItem]
    # purl: str | None = None
    url: str | None = None
    title: str = ""
    nindex_name: str = ""
    # icon: str
    statistics: Statistics
    state: str | None = None


class PriceHistoryAPIRet(RootModel[dict[str, PriceHistoryAttributes]]):
    root: dict[str, PriceHistoryAttributes]

    @classmethod
    def from_response(cls, data: Any) -> PriceHistoryAPIRet | None:
        """Parse an API response, returns None if it has no price history.

        For unknown products the API responds with a zero-filled item that has
        an empty 'price_history', or with an empty list.
        """
        if not isinstance(data, dict) or data.get("result") is False:
            return None

        items = {key: item for key, item in data.items() if item.get("price_history")}
        return cls.model_validate(items) if items else None

    def get_all_urls(self) -> set[str]:
        return {item.url for item in self.root.values() if item.url is not None}

    def replace_urls(self, url_map: dict[str, str]):
        for item in self.root.values():
            if item.url is not None and item.url in url_map:
                item.url = url_map[item.url]
