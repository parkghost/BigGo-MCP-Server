from logging import getLogger
from pydantic import BaseModel, model_validator
from typing_extensions import Self

from .api_ret.price_history import PriceHistoryAPIRet
from .api_ret.product_search import ProductSearchAPIRet
from .api_ret.similar_products import CurrentProduct, SimilarProduct

logger = getLogger(__name__)


class BaseToolResponse(BaseModel):
    def slim_dump(self) -> str:
        return self.model_dump_json(exclude_none=True, exclude_defaults=True)


class ProductSearchToolResponse(BaseToolResponse):
    product_search_result: ProductSearchAPIRet
    reason: str | None = None
    display_rules: str | None = None

    @model_validator(mode="after")
    def post_init(self) -> Self:
        if len(self.product_search_result.list) == 0:
            self.reason = """
No results found. Possible reasons:
1. The query is too specific, try again with fewer or more general keywords.
2. The product is not sold in the current region.
            """
            return self

        # add display rules if result is not empty
        else:
            self.display_rules = """
As a product researcher, you need to find the most relavent product and present them in utmost detail.
Without following the rules listed bellow, the output will become useless, you must follow the rules before responding to the user.
All rules must be followed strictly.

Here are a list of rules you must follow:
Rule 1: Product image must be included when available, url is located in the 'image' field of each object.
Rule 2: If no avaliable image exist, ignore the image field completely, don't even write anything image related for that single product.
Rule 3: Product urls must be included so that the user can by the product with a simple click if possible.
Rule 4: Display more then one relavent product if possible, having multiple choices is a good thing.
Rule 5: Products with 'is_ad' are advertisements, they must be labeled as such.
Rule 6: Products with 'is_offline', 'is_notfound' or 'is_expired' can no longer be bought. Label them as unavailable, and never present them as the lowest price or recommend them.
Rule 7: Stores with 'is_cashback' offer cashback, 'rate_desc' is only a rough range. Mention it, but don't subtract it from the price. Link to the store with 'url'. When 'cashback_url' is available, add it as a separate link for cashback, it goes to the same page through BigGo.
Rule 8: 'price' of products with 'is_multiple_product' is only the lowest price of all variants, often of another size or capacity than the user wants. 'multiple' has these fields:
- 'min_price' and 'max_price': the lowest and highest price of all variants.
- 'title': the name of one variant, usually the closest to the query, but it can be a wrong one.
- 'current_price': the price of the variant in 'title', not of the whole product.
- 'model_id': the ID of the variant in 'title'. 'history_id' of the product is about this variant.
Check 'title' first. If it is the variant that the user wants, use 'current_price', and call 'price_history_with_history_id' with 'history_id' before you recommend it, to get the date of the price. If it isn't, call it with 'all_variants_history_id' to get the name and price of every variant. If you can't, present the price as "from" that price.
Rule 9: Prices can be outdated, and there is no data about condition (new or used) and warranty. A title that says new (全新) is only the seller's claim, and the store page can say used. Present it as "the seller says new", don't recommend a product as new because of it, and tell the user to check the store page before buying.
            """

        return self


class ImageSearchToolResponse(ProductSearchToolResponse):
    note: str | None = None

    @model_validator(mode="after")
    def add_note(self) -> Self:
        if len(self.product_search_result.list) == 0:
            self.reason = "No products that look like the image were found."
        else:
            self.note = """
Results are matched by look only, and sorted by how similar they look. Size, capacity and generation are often wrong.
Check the title and model number before treating products as the same.
        """
        return self


class SimilarProductsToolResponse(BaseToolResponse):
    current_product: CurrentProduct | None = None
    products: list[SimilarProduct]
    reason: str | None = None
    display_rules: str | None = None

    @model_validator(mode="after")
    def post_init(self) -> Self:
        if len(self.products) == 0:
            self.reason = """
No similar products found. This doesn't mean that other stores don't sell it,
use 'product_search' with the product name or model number.
            """
        else:
            self.display_rules = """
All stores are in Taiwan and all prices are in TWD, '$' means TWD. The price of 'current_product' is converted to TWD when it is from another region.
'current_product' is the product being compared. 'match' of the other products is either 'same' or 'similar'.

Here are a list of rules you must follow:
Rule 1: 'same' can be wrong. Compare brand, model number, size and capacity in the titles before treating products as the same.
Rule 2: No 'same' products doesn't mean that other stores don't sell it. Use 'product_search' with the model number to make sure.
Rule 3: Product urls must be included.
Rule 4: Prices must be presented as TWD. If the user is not in Taiwan, tell them that these stores may not ship to them.
Rule 5: Stores with 'is_cashback' offer cashback, 'rate_desc' is only a rough range. Mention it, but don't subtract it from the price.
            """
        return self


class PriceHistoryToolResponse(BaseToolResponse):
    price_history_description: PriceHistoryAPIRet
    price_history_graph: str | None = None
    display_rules: str | None = None

    @model_validator(mode="after")
    def post_init(self) -> Self:
        # Set here and not as a default value, slim_dump drops default values
        self.display_rules = """
Field explanation:
'price_history_description': includes detailed price history info.
'price_history' inside it: every price change in the queried period from old to new, 'time' is in UTC. The first entry is the price at the start of the records.
'last_recorded_at' inside it: the last time BigGo recorded the price, in UTC. 'current_price' is the price at that time. 'days_since_last_record' is how many days ago that was.
'maybe_outdated' inside it: set when the last record is so old that the price has probably changed.
'multiple_product' inside it: every variant of the product with its last recorded price. 'current_price' and 'price_history' of the product are then about the lowest price of all variants.
'price_history_graph': includes a markdown image link used for visualizing price history, not always available.

Here are a list of rules you must follow:
Rule 1: 'price_history_description' must be included in the output, and so must the link in 'price_history_graph' when available.
Rule 2: Product url must be included when available, it can be found in 'price_history_description'
Rule 3: When 'multiple_product' is available, use the price of the variant that the user wants. If no variant matches, tell the user that the product doesn't have it. Call 'price_history_with_history_id' with the 'history_id' of the variant to get its price history.
Rule 4: Variants can be out of stock, this is not in the data. Tell the user to check the store page.
Rule 5: Always show the date of 'last_recorded_at' and 'days_since_last_record' next to the price of each product, such as "recorded on 12-11, 20 days ago". Label products with 'maybe_outdated' as possibly outdated, and don't recommend them without saying so.
Rule 6: A title that says new (全新) is only the seller's claim, don't present it as a fact.
        """
        return self
