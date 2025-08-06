from .django_cart_repository import DjangoCartRepository

__all__ = ["get_cart_repo"]


def get_cart_repo() -> DjangoCartRepository:
    """Вернуть реализацию `ICartRepository` по умолчанию.

    Сейчас это `DjangoCartRepository`, но фабрика оставлена для возможного
    расширения (например, подмена на in-memory при тестировании).
    """
    return DjangoCartRepository() 