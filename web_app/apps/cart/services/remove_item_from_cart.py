"""Сервис удаления позиции из корзины."""
from ..dtos import RemoveItemInDTO, CartDTO
from ..interfaces import ICartRepository
from .add_item_to_cart import _build_cart_dto
from web_app.apps.cart.repos.factory import get_cart_repo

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
    return _build_cart_dto(cart, repo)
