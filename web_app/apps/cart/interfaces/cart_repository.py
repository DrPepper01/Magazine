from typing import Protocol, List, Dict, Any
from decimal import Decimal
from datetime import datetime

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

    def update_cart_expiration(self, cart_id: int, expires_at: datetime) -> None:
        """Обновить время истечения корзины.
        
        Параметры
        ---------
        cart_id : int
            Идентификатор корзины.
        expires_at : datetime
            Новое время истечения корзины.
        """
        ...

    def find_expired_active_carts(self, cutoff_date: datetime) -> List["Cart"]:
        """Найти активные корзины с истекшим сроком.
        
        Параметры
        ---------
        cutoff_date : datetime
            Дата, до которой ищем истекшие корзины.
            
        Возвращает
        ----------
        List[Cart]
            Список истекших активных корзин.
        """
        ...

    def mark_carts_as_abandoned(self, cart_ids: List[int]) -> int:
        """Пометить корзины как брошенные.
        
        Параметры
        ---------
        cart_ids : List[int]
            Список ID корзин для пометки.
            
        Возвращает
        ----------
        int
            Количество обновленных корзин.
        """
        ...

    def delete_old_abandoned_carts(self, cutoff_date: datetime) -> int:
        """Удалить старые брошенные корзины.
        
        Параметры
        ---------
        cutoff_date : datetime
            Дата, до которой удаляем корзины.
            
        Возвращает
        ----------
        int
            Количество удаленных корзин.
        """
        ...

    def get_cart_analytics(self) -> Dict[str, int]:
        """Получить аналитику по корзинам.
        
        Возвращает
        ----------
        Dict[str, int]
            Словарь с метриками корзин.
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