"""Фабрика репозиториев для заказов."""
from .django_order_repository import DjangoOrderRepository

__all__ = ["get_order_repo"]


def get_order_repo() -> DjangoOrderRepository:
    """Получить реализацию `IOrderRepository` по умолчанию.
    
    Возвращает Django-реализацию репозитория заказов.
    Фабрика позволяет легко подменять реализации при тестировании.
    """
    return DjangoOrderRepository() 