from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from typing import List, Optional
from web_app.apps.catalog.domain.entities import Money, ProductId  # reuse common VO


@dataclass(frozen=True)
class CartId:
    value: int


@dataclass(frozen=True)
class CartItemId:
    value: int


@dataclass
class CartItem:
    id: CartItemId
    product_id: ProductId
    quantity: int
    price_at_time: Money


@dataclass
class Cart:
    id: CartId
    user_id: Optional[int]
    session_key: Optional[str]
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime]
    items: List[CartItem]

    @property
    def total_sum(self) -> Decimal:
        return sum(item.price_at_time.amount * item.quantity for item in self.items)

    