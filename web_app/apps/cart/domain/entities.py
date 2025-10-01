from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from typing import List, Optional
from enum import Enum
from apps.catalog.domain.entities import Money, ProductId  # reuse common VO


class CartStatus(Enum):
    """Статус корзины."""
    ACTIVE = 'active'
    ABANDONED = 'abandoned'
    CONVERTED = 'converted'


@dataclass(frozen=True)
class CartId:
    """Value Object для ID корзины."""
    value: int
    
    def __post_init__(self):
        if not isinstance(self.value, int) or self.value <= 0:
            raise ValueError("ID корзины должен быть положительным целым числом")


@dataclass(frozen=True)
class CartItemId:
    """Value Object для ID позиции корзины."""
    value: int
    
    def __post_init__(self):
        if not isinstance(self.value, int) or self.value <= 0:
            raise ValueError("ID позиции корзины должен быть положительным целым числом")


@dataclass
class CartItem:
    """Entity для позиции в корзине."""
    id: CartItemId
    product_id: Optional[ProductId]  # Может быть None если товар удален
    quantity: int
    price_at_time: Money
    discount_amount: Money
    notes: str
    is_product_available: bool = True  # False если товар удален из каталога
    
    def __post_init__(self):
        if self.quantity <= 0:
            raise ValueError("Количество должно быть больше нуля")
        if self.discount_amount.amount < 0:
            raise ValueError("Скидка не может быть отрицательной")
    
    @property
    def final_price(self) -> Money:
        """Итоговая цена с учетом скидки."""
        return Money(
            amount=self.price_at_time.amount - self.discount_amount.amount,
            currency=self.price_at_time.currency
        )
    
    @property
    def subtotal(self) -> Money:
        """Подсумма для данной позиции."""
        return Money(
            amount=self.final_price.amount * self.quantity,
            currency=self.price_at_time.currency
        )


@dataclass
class Cart:
    """Aggregate Root для корзины."""
    id: CartId
    user_id: Optional[int]
    session_key: Optional[str]
    status: CartStatus
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime]
    items: List[CartItem]
    
    def __post_init__(self):
        if not self.user_id and not self.session_key:
            raise ValueError("Корзина должна принадлежать пользователю или сессии")
        if self.items is None:
            self.items = []

    @property
    def total_sum(self) -> Decimal:
        """Общая стоимость корзины."""
        return sum(item.subtotal.amount for item in self.items)
    
    @property
    def total_discount(self) -> Decimal:
        """Общая скидка в корзине."""
        return sum(item.discount_amount.amount * item.quantity for item in self.items)
    
    @property
    def items_count(self) -> int:
        """Общее количество товаров в корзине."""
        return sum(item.quantity for item in self.items)
    
    @property
    def available_items(self) -> List[CartItem]:
        """Только доступные товары (не удаленные из каталога)."""
        return [item for item in self.items if item.is_product_available]
    
    @property
    def unavailable_items(self) -> List[CartItem]:
        """Недоступные товары (удаленные из каталога)."""
        return [item for item in self.items if not item.is_product_available]
    
    def is_empty(self) -> bool:
        """Проверка, пуста ли корзина."""
        return len(self.items) == 0
    
    def is_expired(self) -> bool:
        """Проверка, истекла ли корзина."""
        if not self.expires_at:
            return False
        return datetime.now() > self.expires_at
    
    def has_unavailable_items(self) -> bool:
        """Есть ли в корзине недоступные товары."""
        return len(self.unavailable_items) > 0

    