import pytest
from django.core.exceptions import ValidationError
from apps.cart.models import Cart, CartItem

pytestmark = pytest.mark.django_db

def test_cart_creation(user):
    """Тест создания корзины"""
    cart = Cart.objects.create(user=user)
    assert cart.pk is not None
    assert cart.user == user
    assert cart.session_key is None

def test_cart_creation_for_anonymous():
    """Тест создания корзины для анонимного пользователя"""
    cart = Cart.objects.create(session_key="test_session")
    assert cart.pk is not None
    assert cart.user is None
    assert cart.session_key == "test_session"

def test_cart_str_representation(user):
    """Тест строкового представления корзины"""
    cart = Cart.objects.create(user=user)
    assert str(cart) == f"Cart ({user})"

    anon_cart = Cart.objects.create(session_key="test_session")
    assert str(anon_cart) == "Cart (test_session)"

def test_cart_unique_constraint(user):
    """Тест уникальности корзины для пользователя и сессии"""
    Cart.objects.create(user=user)
    cart = Cart(user=user)
    with pytest.raises(ValidationError):
        cart.full_clean()

def test_cart_item_creation(cart, product):
    """Тест создания позиции в корзине"""
    cart_item = CartItem.objects.create(
        cart=cart,
        product=product,
        quantity=2,
        price_at_time=product.price
    )
    assert cart_item.pk is not None
    assert cart_item.quantity == 2
    assert cart_item.cart == cart
    assert cart_item.product == product

def test_cart_item_str_representation(cart, product):
    """Тест строкового представления позиции в корзине"""
    cart_item = CartItem.objects.create(
        cart=cart,
        product=product,
        quantity=2,
        price_at_time=product.price
    )
    assert str(cart_item) == f"2 x {product.name}"

@pytest.mark.parametrize("quantity", [
    -1,  # отрицательное количество
    0,   # нулевое количество
])
def test_cart_item_invalid_quantity(cart, product, quantity):
    """Тест на недопустимые значения количества товара"""
    cart_item = CartItem(
        cart=cart,
        product=product,
        quantity=quantity,
        price_at_time=product.price
    )
    with pytest.raises(ValidationError):
        cart_item.full_clean()

def test_cart_item_unique_constraint(cart, product):
    """Тест уникальности товара в корзине"""
    CartItem.objects.create(cart=cart, product=product, quantity=1, price_at_time=product.price)
    cart_item = CartItem(cart=cart, product=product, quantity=2)
    with pytest.raises(ValidationError):
        cart_item.full_clean() 