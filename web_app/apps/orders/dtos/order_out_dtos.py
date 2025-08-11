"""Исходящие DTO для заказов."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

__all__ = [
    "OrderItemOutDTO",
    "OrderOutDTO",
    "OrderSummaryOutDTO",
    "OrderListOutDTO",
]


@dataclass(frozen=True)
class ProductSnapshotDTO:
    """DTO снимка товара."""
    product_id: int
    name: str
    sku: str


@dataclass(frozen=True)
class OrderItemOutDTO:
    """DTO позиции заказа для API."""
    id: int
    product_snapshot: ProductSnapshotDTO
    quantity: int
    price: Decimal
    currency: str
    total_price: Decimal


@dataclass(frozen=True)
class CustomerInfoDTO:
    """DTO информации о покупателе."""
    full_name: str
    phone: str
    address: str


@dataclass(frozen=True)
class OrderOutDTO:
    """Полный DTO заказа для API."""
    id: int
    order_number: str
    user_id: Optional[int]
    customer_info: CustomerInfoDTO
    status: str
    items: List[OrderItemOutDTO]
    total_amount: Decimal
    currency: str
    items_count: int
    created_at: datetime
    updated_at: datetime
    paid_at: Optional[datetime]
    delivered_at: Optional[datetime]


@dataclass(frozen=True)
class OrderSummaryOutDTO:
    """Краткий DTO заказа для списков."""
    id: int
    order_number: str
    status: str
    total_amount: Decimal
    currency: str
    items_count: int
    created_at: datetime


@dataclass(frozen=True)
class OrderListOutDTO:
    """DTO для списка заказов с пагинацией."""
    orders: List[OrderSummaryOutDTO]
    total_count: int
    page: int
    per_page: int
    total_pages: int 