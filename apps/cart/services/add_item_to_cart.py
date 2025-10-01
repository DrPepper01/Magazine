"""Сервис "Add Item to Cart".

Добавляет товар в корзину, выполняя все необходимые бизнес-проверки.
Используется как единый вход для контроллера и других use-case-ов.
Работает только с доменными сущностями и DTO.
"""
from decimal import Decimal

from ..dtos import AddItemInDTO, CartDTO, CartItemDTO
from ..interfaces import ICartRepository
from ..domain.entities import Cart, CartItem
from apps.cart.repos.factory import get_cart_repo
from apps.catalog.repos.factory import get_product_repo
from apps.catalog.interfaces.product_repository import IProductRepository
from apps.catalog.domain.entities import ProductId
from ..exceptions import (
    ProductNotFoundError,
    ProductNotAvailableError,
    InsufficientStockError,
    MaxItemQuantityError
)
from .cart_lifecycle import update_cart_expiration
from .cart_dto_mapper import cart_to_dto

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
    cart_item = cart_repo.add_item(cart, dto.product_id, dto.quantity)
    
    # Обновляем время истечения корзины при каждом добавлении товара
    update_cart_expiration(cart.id.value)

    # Получаем обновленную корзину и возвращаем DTO
    updated_cart = cart_repo.get_cart(cart.id.value)
    return cart_to_dto(updated_cart)
