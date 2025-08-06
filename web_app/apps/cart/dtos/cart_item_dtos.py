from dataclasses import dataclass

__all__ = ["CartItemDTO"]


@dataclass(frozen=True)
class CartItemDTO:
    id: int
    product_id: int
    quantity: int
    price: float  # price fixed at time of adding 