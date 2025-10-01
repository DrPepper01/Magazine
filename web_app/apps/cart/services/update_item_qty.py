"""Сервис обновления количества позиции в корзине."""
from ..dtos import UpdateItemInDTO, CartDTO
from ..interfaces import ICartRepository
from ..domain.entities import Cart
from .cart_lifecycle import update_cart_expiration
from .cart_dto_mapper import cart_to_dto
from apps.cart.repos.factory import get_cart_repo

def handle(dto: UpdateItemInDTO, repo: ICartRepository = None) -> CartDTO:
    """Обновить количество конкретного товара.

    Параметры
    ---------
    dto : UpdateItemInDTO
        DTO c идентификаторами корзины/товара и новым количеством.
    repo : ICartRepository, optional
        Репозиторий корзины.

    Возвращает
    ----------
    CartDTO
        Состояние корзины после изменения.
    """
    repo = repo or get_cart_repo()
    cart = repo.get_cart(dto.cart_id)
    # Атомарно обновляем количество позиции
    updated_item = repo.update_item_quantity(cart, dto.product_id, dto.quantity)
    
    # Обновляем время истечения корзины при изменении количества
    update_cart_expiration(cart.id.value)
    
    # Получаем обновленную корзину и возвращаем DTO
    updated_cart = repo.get_cart(cart.id.value)
    return cart_to_dto(updated_cart)
