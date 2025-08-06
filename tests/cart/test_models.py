import pytest
from django.db import IntegrityError
from model_bakery import baker
from apps.cart.models import Cart, CartItem

pytestmark = pytest.mark.django_db

def test_cart_str_with_user():
    cart = baker.make(Cart, user__username="alice", user__role="customer")
    expected = f"Cart ({cart.user})"
    assert str(cart) == expected


def test_cart_str_with_session_key():
    cart = baker.make(Cart, user=None, session_key="abc123")
    assert str(cart) == "Cart (abc123)"


def test_cart_str_without_user_or_session_key():
    cart = baker.make(Cart, user=None, session_key=None)
    assert str(cart) == "Cart (None)"


def test_cart_has_items_related_name():
    cart = baker.make(Cart)
    items = baker.make(CartItem, cart=cart, _quantity=3)
    assert cart.items.count() == 3
    for item in items:
        assert item.cart == cart


def test_cart_item_str():
    item = baker.make(CartItem, quantity=3)
    assert str(item) == f"{item.quantity} x {item.product.name}"


def test_cartitem_unique_constraint():
    cart = baker.make(Cart)
    product = baker.make("catalog.Product")
    baker.make(CartItem, cart=cart, product=product)

    with pytest.raises(IntegrityError):
        baker.make(CartItem, cart=cart, product=product)


def test_cartitem_quantity_zero_should_be_allowed():
    item = baker.make(CartItem, quantity=0)
    assert item.quantity == 0


def test_cartitem_quantity_negative_should_fail():
    # в модели quantity — PositiveIntegerField, тестим защиту
    with pytest.raises(IntegrityError):
        CartItem.objects.create(
            cart=baker.make(Cart),
            product=baker.make("catalog.Product"),
            quantity=-1
        )
