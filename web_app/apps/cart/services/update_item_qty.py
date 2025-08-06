"""Сервис обновления количества позиции в корзине."""
from ..dtos import UpdateItemInDTO, CartDTO
from ..interfaces import ICartRepository
from .add_item_to_cart import _build_cart_dto
from web_app.apps.cart.repos.factory import get_cart_repo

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
    repo.update_item_quantity(cart, dto.product_id, dto.quantity)
    return _build_cart_dto(cart, repo)
