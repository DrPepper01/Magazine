"""Сервис получения или создания корзины."""
from ..dtos import GetCartInDTO, CartDTO
from ..interfaces import ICartRepository
from ..domain.entities import Cart
from apps.cart.repos.factory import get_cart_repo
from .cart_dto_mapper import cart_to_dto

def handle(dto: GetCartInDTO, repo: ICartRepository = None) -> CartDTO:
    """Вернуть DTO корзины.

    Если `dto.cart_id` передан – берём существующую корзину.
    Иначе создаём/получаем корзину по связке (`user_id`, `session_key`).

    Параметры
    ---------
    dto : GetCartInDTO
        Входные данные.
    repo : ICartRepository, optional
        Репозиторий корзины.

    Возвращает
    ----------
    CartDTO
        Текущее состояние корзины.
    """
    repo = repo or get_cart_repo()
    if dto.cart_id:
        cart = repo.get_cart(dto.cart_id)
    else:
        cart = repo.get_or_create_cart(user_id=dto.user_id,
                                       session_key=dto.session_key)
    return cart_to_dto(cart)
