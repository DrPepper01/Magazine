from .django_product_repository import DjangoProductRepository

__all__ = ["get_product_repo"]


def get_product_repo() -> DjangoProductRepository:
    """Получить репозиторий продуктов по умолчанию (Django ORM)."""
    return DjangoProductRepository() 