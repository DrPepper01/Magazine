from typing import Protocol, List
from decimal import Decimal

__all__ = ["ICartRepository"]


class ICartRepository(Protocol):
    """Интерфейс репозитория корзины.
    
    Работает только с доменными сущностями Cart и CartItem,
    полностью изолируя слой приложения от деталей ORM.
    """
    
    # ─── Cart operations ─────────────────────────────────────────────────────
    
    def get_or_create_cart(self, *, user_id: int | None, session_key: str | None) -> "Cart":
        """Получить существующую корзину или создать новую.
        
        Возвращает доменную сущность Cart.
        """
        ...

    def get_cart(self, cart_id: int) -> "Cart":
        """Получить корзину по ID.
        
        Возвращает доменную сущность Cart.
        """
        ...

    # ─── CartItem operations ─────────────────────────────────────────────────

    def add_item(self, cart: "Cart", product_id: int, quantity: int) -> "CartItem":
        """Добавить товар в корзину.
        
        Возвращает доменную сущность CartItem.
        """
        ...

    def list_items(self, cart: "Cart") -> List["CartItem"]:
        """Получить список позиций корзины.
        
        Возвращает список доменных сущностей CartItem.
        """
        ...

    def remove_item(self, cart: "Cart", product_id: int) -> None:
        """Удалить товар из корзины."""
        ...

    def update_item_quantity(self, cart: "Cart", product_id: int, new_quantity: int) -> "CartItem":
        """Обновить количество товара в корзине.
        
        Возвращает обновленную доменную сущность CartItem.
        """
        ...

    # ─── Calculations ────────────────────────────────────────────────────────

    def cart_total(self, cart: "Cart") -> Decimal:
        """Рассчитать общую стоимость корзины.
        
        Использует доменную логику из сущности Cart.
        """
        ... 