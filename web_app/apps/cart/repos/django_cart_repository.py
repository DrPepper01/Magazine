"""Django-реализация репозитория корзины.

Инкапсулирует всю работу с ORM-моделями `Cart` и `CartItem`,
предоставляя чистый API, описанный интерфейсом `ICartRepository`.
Все публичные методы оборачиваются в транзакции там, где требуется
атомарность.
"""
from django.db import transaction
from django.db.models import F, Sum

from web_app.apps.cart.models import Cart, CartItem
from web_app.apps.cart.interfaces import ICartRepository

__all__ = ["DjangoCartRepository"]


class DjangoCartRepository(ICartRepository):
    """Django-репозиторий корзины на базе моделей `Cart` и `CartItem`."""

    @transaction.atomic
    def get_or_create_cart(self, *, user_id=None, session_key=None):
        """Получить существующую корзину или создать новую.

        Параметры
        ---------
        user_id : int | None
            Идентификатор пользователя (может отсутствовать для анонимов).
        session_key : str | None
            Ключ сессии браузера для анонимных корзин.
        """
        cart, _ = Cart.objects.get_or_create(user_id=user_id, session_key=session_key)
        return cart

    def get_cart(self, cart_id):
        """Возвратить корзину по ID или вызвать `DoesNotExist`."""
        return Cart.objects.get(id=cart_id)

    # ─── CartItem operations ────────────────────────────────────────────────────

    @transaction.atomic
    def add_item(self, cart, product_id, quantity=1):
        """Добавить товар к корзине или увеличить количество существующего.

        Возвращает объект `CartItem` после сохранения/обновления.
        """
        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product_id=product_id,
            defaults={"quantity": quantity},
        )
        if not created:
            item.quantity = F("quantity") + quantity
            item.save(update_fields=["quantity"])
            item.refresh_from_db()
        return item

    def list_items(self, cart):
        """Вернуть QuerySet позиций корзины с предзагруженным продуктом."""
        return CartItem.objects.select_related("product").filter(cart=cart)

    # Data snapshot -----------------------------------------------------------

    def fetch_items_snapshot(self, cart):
        """Вернуть список словарей с данными позиций для сервисного слоя."""
        return list(
            self.list_items(cart).values(
                "id", "product_id", "quantity", price=F("product__price")
            )
        )

    def remove_item(self, cart, product_id):
        """Удалить позицию из корзины целиком."""
        CartItem.objects.filter(cart=cart, product_id=product_id).delete()

    @transaction.atomic
    def update_item_quantity(self, cart, product_id, new_quantity):
        """Атомарно установить новое количество для позиции."""
        item = CartItem.objects.select_for_update().get(cart=cart, product_id=product_id)
        item.quantity = new_quantity
        item.save(update_fields=["quantity"])
        item.refresh_from_db()
        return item

    # ─── Calculations ──────────────────────────────────────────────────────────

    def cart_total(self, cart):
        """Рассчитать общую стоимость корзины (quantity × price)."""
        return (
            CartItem.objects.filter(cart=cart)
            .aggregate(total=Sum(F("quantity") * F("product__price")))
            .get("total")
            or 0
        ) 