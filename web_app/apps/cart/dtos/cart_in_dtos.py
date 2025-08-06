from dataclasses import dataclass
from datetime import datetime

__all__ = [
    "AddItemInDTO",
    "UpdateItemInDTO",
    "RemoveItemInDTO",
    "GetCartInDTO",
]


# ─── Inbound DTOs ──────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class AddItemInDTO:
    cart_id: int | None  # либо None, если корзина ещё не создана
    product_id: int
    quantity: int = 1
    session_key: str | None = None
    user_id: int | None = None


@dataclass(frozen=True)
class UpdateItemInDTO:
    cart_id: int
    product_id: int
    quantity: int  # новое значение


@dataclass(frozen=True)
class RemoveItemInDTO:
    cart_id: int
    product_id: int


@dataclass(frozen=True)
class GetCartInDTO:
    cart_id: int | None
    user_id: int | None
    session_key: str | None 