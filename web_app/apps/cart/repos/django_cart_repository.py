"""Django-реализация репозитория корзины.

Инкапсулирует всю работу с ORM-моделями `Cart` и `CartItem`,
предоставляя чистый API, описанный интерфейсом `ICartRepository`.
Все публичные методы оборачиваются в транзакции там, где требуется
атомарность.
"""
from django.db import transaction
from django.db.models import F, Sum
from decimal import Decimal

from apps.cart.models import Cart as CartORM, CartItem as CartItemORM
from apps.cart.domain.entities import Cart, CartItem, CartId, CartItemId, CartStatus
from apps.cart.interfaces import ICartRepository
from apps.catalog.models import Product
from apps.catalog.domain.entities import ProductId, Money

__all__ = ["DjangoCartRepository"]


class DjangoCartRepository(ICartRepository):
    """Django-репозиторий корзины на базе моделей `Cart` и `CartItem`."""

    # ─── Mappers ────────────────────────────────────────────────────────────

    def _map_cart_item_to_domain(self, cart_item_orm: CartItemORM) -> CartItem:
        """Маппинг ORM CartItem в доменную сущность."""
        return CartItem(
            id=CartItemId(cart_item_orm.id),
            product_id=ProductId(cart_item_orm.product_id) if cart_item_orm.product_id else None,
            quantity=cart_item_orm.quantity,
            price_at_time=Money(cart_item_orm.price_at_time),
            discount_amount=Money(cart_item_orm.discount_amount),
            notes=cart_item_orm.notes or "",
            is_product_available=cart_item_orm.product is not None
        )

    def _map_cart_to_domain(self, cart_orm: CartORM, items: list[CartItemORM] = None) -> Cart:
        """Маппинг ORM Cart в доменную сущность."""
        if items is None:
            items = list(cart_orm.items.select_related('product').all())
        
        domain_items = [self._map_cart_item_to_domain(item) for item in items]
        
        return Cart(
            id=CartId(cart_orm.id),
            user_id=cart_orm.user_id,
            session_key=cart_orm.session_key,
            status=CartStatus(cart_orm.status),
            created_at=cart_orm.created_at,
            updated_at=cart_orm.updated_at,
            expires_at=cart_orm.expires_at,
            items=domain_items
        )

    # ─── Repository Methods ─────────────────────────────────────────────────

    @transaction.atomic
    def get_or_create_cart(self, *, user_id=None, session_key=None) -> Cart:
        """Получить существующую корзину или создать новую.

        Параметры
        ---------
        user_id : int | None
            Идентификатор пользователя (может отсутствовать для анонимов).
        session_key : str | None
            Ключ сессии браузера для анонимных корзин.
            
        Возвращает
        ----------
        Cart
            Доменная сущность корзины.
        """
        cart_orm, _ = CartORM.objects.get_or_create(
            user_id=user_id, 
            session_key=session_key
        )
        return self._map_cart_to_domain(cart_orm)

    def get_cart(self, cart_id: int) -> Cart:
        """Возвратить корзину по ID или вызвать `DoesNotExist`.
        
        Параметры
        ---------
        cart_id : int
            ID корзины.
            
        Возвращает
        ----------
        Cart
            Доменная сущность корзины.
        """
        cart_orm = CartORM.objects.get(id=cart_id)
        return self._map_cart_to_domain(cart_orm)

    # ─── CartItem operations ────────────────────────────────────────────────────

    @transaction.atomic
    def add_item(self, cart: Cart, product_id: int, quantity: int = 1) -> CartItem:
        """Добавить товар к корзине или увеличить количество существующего.

        Параметры
        ---------
        cart : Cart
            Доменная сущность корзины.
        product_id : int
            ID товара.
        quantity : int
            Количество для добавления.
            
        Возвращает
        ----------
        CartItem
            Доменная сущность добавленной позиции.
        """
        product = Product.objects.get(id=product_id)
        item_orm, created = CartItemORM.objects.get_or_create(
            cart_id=cart.id.value,
            product_id=product_id,
            defaults={
                "quantity": quantity,
                "price_at_time": product.price,
                "discount_amount": 0,
                "notes": "",
            },
        )
        if not created:
            item_orm.quantity = F("quantity") + quantity
            item_orm.save(update_fields=["quantity"])
            item_orm.refresh_from_db()
        
        return self._map_cart_item_to_domain(item_orm)

    def list_items(self, cart: Cart) -> list[CartItem]:
        """Вернуть список позиций корзины как доменные сущности.
        
        Параметры
        ---------
        cart : Cart
            Доменная сущность корзины.
            
        Возвращает
        ----------
        list[CartItem]
            Список доменных сущностей позиций корзины.
        """
        items_orm = CartItemORM.objects.select_related("product").filter(cart_id=cart.id.value)
        return [self._map_cart_item_to_domain(item) for item in items_orm]

    def remove_item(self, cart: Cart, product_id: int) -> None:
        """Удалить позицию из корзины целиком.
        
        Параметры
        ---------
        cart : Cart
            Доменная сущность корзины.
        product_id : int
            ID товара для удаления.
        """
        CartItemORM.objects.filter(cart_id=cart.id.value, product_id=product_id).delete()

    @transaction.atomic
    def update_item_quantity(self, cart: Cart, product_id: int, new_quantity: int) -> CartItem:
        """Атомарно установить новое количество для позиции.
        
        Параметры
        ---------
        cart : Cart
            Доменная сущность корзины.
        product_id : int
            ID товара.
        new_quantity : int
            Новое количество.
            
        Возвращает
        ----------
        CartItem
            Обновленная доменная сущность позиции.
        """
        item_orm = CartItemORM.objects.select_for_update().get(
            cart_id=cart.id.value, 
            product_id=product_id
        )
        item_orm.quantity = new_quantity
        item_orm.save(update_fields=["quantity"])
        item_orm.refresh_from_db()
        return self._map_cart_item_to_domain(item_orm)

    # ─── Calculations ──────────────────────────────────────────────────────────

    def cart_total(self, cart: Cart) -> Decimal:
        """Рассчитать общую стоимость корзины.
        
        Использует доменную логику из сущности Cart.
        
        Параметры
        ---------
        cart : Cart
            Доменная сущность корзины.
            
        Возвращает
        ----------
        Decimal
            Общая стоимость корзины.
        """
        return cart.total_sum 