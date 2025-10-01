"""Сервис удаления позиции из корзины."""
from ..dtos import RemoveItemInDTO, CartDTO
from ..interfaces import ICartRepository
from ..domain.entities import Cart
from .cart_lifecycle import update_cart_expiration
from .cart_dto_mapper import cart_to_dto
from apps.cart.repos.factory import get_cart_repo

def handle(dto: RemoveItemInDTO, repo: ICartRepository = None) -> CartDTO:
    """Удалить товар из корзины.

    Параметры
    ---------
    dto : RemoveItemInDTO
        DTO с идентификаторами корзины и товара.
    repo : ICartRepository, optional
        Репозиторий корзины.

    Возвращает
    ----------
    CartDTO
        Актуальное состояние корзины.
    """
    repo = repo or get_cart_repo()
    cart = repo.get_cart(dto.cart_id)
    repo.remove_item(cart, dto.product_id)
    
    # Обновляем время истечения корзины при удалении товара
    update_cart_expiration(cart.id)
    
    return _build_cart_dto(cart, repo)
