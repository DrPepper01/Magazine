from dataclasses import dataclass
from datetime import datetime
from typing import List

from .cart_item_dtos import CartItemDTO

__all__ = ["CartDTO"]


@dataclass(frozen=True)
class CartDTO:
    id: int
    owner: int | None
    session_key: str | None
    created_at: datetime
    total_sum: float
    items: List[CartItemDTO] 