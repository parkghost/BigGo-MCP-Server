from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field, RootModel, field_validator, model_validator


# Prices without a newer record than this are marked as outdated
OUTDATED_AFTER_DAYS = 30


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


class PriceChange(BaseModel):
    time: str
    price: float


class Variant(BaseModel):
    history_id: str
    name: str = ""
    price: float | None = None


def _format_time(epoch_ms: float) -> str:
    time = datetime.fromtimestamp(epoch_ms / 1000, tz=timezone.utc)
    return time.strftime("%Y-%m-%dT%H:%MZ")


class PriceHistoryAttributes(BaseModel):
    symbol: str
    currency: str
    nindex: str
    oid: str
    current_price: float
    last_recorded_at: str | None = None
    days_since_last_record: int | None = None
    maybe_outdated: bool = False
    # Only filled when the product is queried without a variant in its history id
    multiple_product: list[Variant] = Field(default_factory=list)
    # datetime_format: str
    price_history: list[PriceChange] = Field(default_factory=list)
    # purl: str | None = None
    url: str | None = None
    title: str = ""
    nindex_name: str = ""
    # icon: str
    statistics: Statistics
    state: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _add_last_record(cls, data: Any) -> Any:
        """Keep the time of the last point, it is dropped when the price is unchanged"""
        if isinstance(data, dict) and (points := data.get("price_history")):
            last = max(point["x"] for point in points)
            age = datetime.now(timezone.utc).timestamp() - last / 1000
            days = max(0, int(age // 86400))
            return {
                **data,
                "last_recorded_at": _format_time(last),
                "days_since_last_record": days,
                "maybe_outdated": days > OUTDATED_AFTER_DAYS,
            }
        return data

    @field_validator("multiple_product", mode="before")
    @classmethod
    def _ignore_missing_variants(cls, value: Any) -> Any:
        return value if isinstance(value, list) else []

    @field_validator("price_history", mode="before")
    @classmethod
    def _parse_price_history(cls, value: Any) -> Any:
        """Convert chart points {"x": <epoch ms>, "y": <price>} to price changes

        The API also has points where the price stayed the same, these are dropped.
        """
        changes: list[dict[str, Any]] = []
        for point in sorted(value, key=lambda p: p["x"]):
            if changes and changes[-1]["price"] == point["y"]:
                continue
            changes.append({"time": _format_time(point["x"]), "price": point["y"]})
        return changes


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
