"""Входящие DTO для заказов."""
from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional

__all__ = [
    "CreateOrderInDTO",
    "CreateOrderItemInDTO", 
    "UpdateOrderStatusInDTO",
    "GetOrderInDTO",
]


@dataclass(frozen=True)
class CreateOrderItemInDTO:
    """DTO для создания позиции заказа."""
    product_id: int
    quantity: int
    # Цена будет взята из каталога на момент создания


@dataclass(frozen=True)
class CreateOrderInDTO:
    """DTO для создания заказа."""
    user_id: Optional[int]  # None для гостевых заказов
    full_name: str
    phone: str
    address: str
    items: List[CreateOrderItemInDTO]


@dataclass(frozen=True)
class UpdateOrderStatusInDTO:
    """DTO для обновления статуса заказа."""
    order_id: int
    new_status: str
    notes: Optional[str] = None


@dataclass(frozen=True)
class GetOrderInDTO:
    """DTO для получения заказа."""
    order_id: Optional[int] = None
    order_number: Optional[str] = None
    user_id: Optional[int] = None 