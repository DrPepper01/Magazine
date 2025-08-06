"""Сервис "Add Item to Cart".

Добавляет товар в корзину, выполняя все необходимые бизнес-проверки.
Используется как единый вход для контроллера и других use-case-ов.
"""
from ..dtos import AddItemInDTO, CartDTO, CartItemDTO
from ..interfaces import ICartRepository
from web_app.apps.cart.repos.factory import get_cart_repo
from web_app.apps.catalog.repos.factory import get_product_repo
from web_app.apps.catalog.interfaces.product_repository import IProductRepository
from web_app.apps.catalog.domain.entities import ProductId
from ..exceptions import (
    ProductNotFoundError,
    ProductNotAvailableError,
    InsufficientStockError,
    MaxItemQuantityError
)

MAX_ITEM_QUANTITY = 10


def handle(
    dto: AddItemInDTO,
    cart_repo: ICartRepository | None = None,
    product_repo: IProductRepository | None = None,
) -> CartDTO:
    """Добавить позицию в корзину.

    Параметры
    ---------
    dto : AddItemInDTO
        Входные данные (ид корзины, товар, количество).
    cart_repo : ICartRepository, optional
        Репозиторий корзины (по умолчанию Django-реализация).
    product_repo : IProductRepository, optional
        Репозиторий продуктов каталога.

    Возвращает
    ----------
    CartDTO
        Актуальное состояние корзины после добавления товара.

    Исключения
    ----------
    ProductNotFoundError
        Товар не найден.
    ProductNotAvailableError
        Товар деактивирован.
    InsufficientStockError
        Недостаточно остатков.
    MaxItemQuantityError
        Превышено допустимое количество одного товара.
    """
    cart_repo = cart_repo or get_cart_repo()
    product_repo = product_repo or get_product_repo()

    # Проверка бизнес-правил
    if dto.quantity > MAX_ITEM_QUANTITY:
        raise MaxItemQuantityError(
            f"Maximum {MAX_ITEM_QUANTITY} items of one product allowed"
        )

    # Проверка доступности товара через ProductRepository
    product = product_repo.get_by_id(ProductId(dto.product_id))
    if product is None:
        raise ProductNotFoundError("Product not found")
    if not product.is_active:
        raise ProductNotAvailableError("Product is not available")
    if product.stock < dto.quantity:
        raise InsufficientStockError(
            f"Only {product.stock} items available in stock"
        )

    # Если все проверки пройдены, добавляем товар в корзину
    cart = cart_repo.get_or_create_cart(
        user_id=dto.user_id, session_key=dto.session_key
    )
    cart_repo.add_item(cart, dto.product_id, dto.quantity)

    # Собираем DTO ответа
    return _build_cart_dto(cart, cart_repo)

def _build_cart_dto(cart, repo) -> CartDTO:
    """Сформировать DTO корзины, не завися от ORM-моделей."""
    snapshot = repo.fetch_items_snapshot(cart)
    items = [CartItemDTO(**item) for item in snapshot]
    total = repo.cart_total(cart)
    return CartDTO(id=cart.id, owner=cart.user_id,
                   session_key=cart.session_key,
                   created_at=cart.created_at,
                   items=items, total_sum=total)
