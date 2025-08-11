"""Интерфейс репозитория заказов."""
from typing import Protocol, List, Optional
from apps.orders.domain.entities import Order, OrderId, OrderStatus

__all__ = ["IOrderRepository"]


class IOrderRepository(Protocol):
    """Интерфейс репозитория для работы с заказами."""

    def create(self, order: Order) -> Order:
        """Создать новый заказ."""
        ...

    def get_by_id(self, order_id: OrderId) -> Optional[Order]:
        """Получить заказ по ID."""
        ...

    def get_by_order_number(self, order_number: str) -> Optional[Order]:
        """Получить заказ по номеру."""
        ...

    def list_by_user(self, user_id: int, limit: int = 50, offset: int = 0) -> List[Order]:
        """Получить заказы пользователя с пагинацией."""
        ...

    def list_by_status(self, status: OrderStatus, limit: int = 50, offset: int = 0) -> List[Order]:
        """Получить заказы по статусу с пагинацией."""
        ...

    def update(self, order: Order) -> Order:
        """Обновить заказ."""
        ...

    def count_by_user(self, user_id: int) -> int:
        """Подсчитать количество заказов пользователя."""
        ...

    def exists_by_order_number(self, order_number: str) -> bool:
        """Проверить существование заказа по номеру."""
        ... 