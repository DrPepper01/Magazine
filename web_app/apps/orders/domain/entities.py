"""Доменные сущности приложения Orders.

В соответствии с принципами чистой архитектуры, сущности отражают
бизнес-правила заказов, не завися от деталей инфраструктуры.
"""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import List, Optional
from django.utils import timezone


class OrderStatus(Enum):
    """Статусы заказа."""
    PENDING = "pending"
    PAID = "paid"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class OrderId:
    """Value Object для идентификатора заказа."""
    value: int


@dataclass(frozen=True)
class OrderItemId:
    """Value Object для идентификатора позиции заказа."""
    value: int


@dataclass(frozen=True)
class ProductSnapshot:
    """Снимок информации о товаре на момент заказа.
    
    Защищает от изменений в каталоге после оформления заказа.
    """
    product_id: int
    name: str
    sku: str


@dataclass(frozen=True)
class Money:
    """Value Object для денежных сумм."""
    amount: Decimal
    currency: str = "KZT"

    def __post_init__(self):
        if self.amount < 0:
            raise ValueError("Amount cannot be negative")


@dataclass(frozen=True)
class CustomerInfo:
    """Информация о покупателе."""
    full_name: str
    phone: str
    address: str


@dataclass
class OrderItem:
    """Позиция в заказе."""
    id: OrderItemId
    product_snapshot: ProductSnapshot
    quantity: int
    price: Money  # цена за единицу

    def __post_init__(self):
        if self.quantity <= 0:
            raise ValueError("Quantity must be positive")
        if self.price.amount < 0:
            raise ValueError("Price cannot be negative")

    @property
    def total_price(self) -> Money:
        """Общая стоимость позиции."""
        return Money(
            amount=self.price.amount * self.quantity,
            currency=self.price.currency
        )


@dataclass
class Order:
    """Агрегат заказа."""
    id: OrderId
    order_number: str
    user_id: Optional[int]
    customer_info: CustomerInfo
    status: OrderStatus
    items: List[OrderItem]
    created_at: datetime
    updated_at: datetime
    paid_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None

    def __post_init__(self):
        if not self.items:
            raise ValueError("Order must have at least one item")
        if not self.order_number.strip():
            raise ValueError("Order number cannot be empty")

    @property
    def total_amount(self) -> Money:
        """Общая сумма заказа."""
        if not self.items:
            return Money(Decimal("0"))
        
        total = sum(item.total_price.amount for item in self.items)
        # Предполагаем, что все позиции в одной валюте
        currency = self.items[0].price.currency
        return Money(total, currency)

    @property
    def items_count(self) -> int:
        """Общее количество товаров в заказе."""
        return sum(item.quantity for item in self.items)

    def can_be_cancelled(self) -> bool:
        """Может ли заказ быть отменён."""
        return self.status in [OrderStatus.PENDING, OrderStatus.PAID]

    def can_be_delivered(self) -> bool:
        """Может ли заказ быть помечен как доставленный."""
        return self.status == OrderStatus.SHIPPED

    def mark_as_paid(self, paid_at: datetime) -> None:
        """Пометить заказ как оплаченный."""
        if self.status != OrderStatus.PENDING:
            raise ValueError(f"Cannot mark order as paid from status {self.status.value}")
        self.status = OrderStatus.PAID
        self.paid_at = paid_at
        self.updated_at = timezone.now()

    def mark_as_shipped(self) -> None:
        """Пометить заказ как отгруженный."""
        if self.status != OrderStatus.PAID:
            raise ValueError(f"Cannot mark order as shipped from status {self.status.value}")
        self.status = OrderStatus.SHIPPED
        self.updated_at = timezone.now()

    def mark_as_delivered(self, delivered_at: datetime) -> None:
        """Пометить заказ как доставленный."""
        if not self.can_be_delivered():
            raise ValueError(f"Cannot mark order as delivered from status {self.status.value}")
        self.status = OrderStatus.DELIVERED
        self.delivered_at = delivered_at
        self.updated_at = timezone.now()

    def cancel(self) -> None:
        """Отменить заказ."""
        if not self.can_be_cancelled():
            raise ValueError(f"Cannot cancel order with status {self.status.value}")
        self.status = OrderStatus.CANCELLED
        self.updated_at = timezone.now() 