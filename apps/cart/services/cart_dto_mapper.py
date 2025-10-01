"""Утилиты для маппинга доменных сущностей в DTO."""

from ..dtos import CartDTO, CartItemDTO
from ..domain.entities import Cart


def cart_to_dto(cart: Cart) -> CartDTO:
    """Сформировать DTO корзины из доменной сущности.
    
    Параметры
    ---------
    cart : Cart
        Доменная сущность корзины.
        
    Возвращает
    ----------
    CartDTO
        DTO корзины для передачи на уровень контроллеров.
    """
    items = [
        CartItemDTO(
            id=item.id.value,
            product_id=item.product_id.value if item.product_id else None,
            quantity=item.quantity,
            price=float(item.price_at_time.amount),
            is_product_available=item.is_product_available
        )
        for item in cart.items
    ]
    
    return CartDTO(
        id=cart.id.value,
        owner=cart.user_id,
        session_key=cart.session_key,
        created_at=cart.created_at,
        items=items,
        total_sum=float(cart.total_sum)
    )
