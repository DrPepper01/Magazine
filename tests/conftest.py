import pytest
from django.contrib.auth import get_user_model
from model_bakery import baker
from apps.cart.models import Cart

@pytest.fixture
def user():
    return get_user_model().objects.create_user(
        username="john",
        email="john@example.com",
        password="pass",
    )

@pytest.fixture
def category():
    return baker.make("catalog.Category", name="Laptops")

@pytest.fixture
def brand():
    return baker.make("catalog.Brand", name="Apple")

@pytest.fixture
def product(category, brand):
    return baker.make(
        "catalog.Product",
        name="MacBook Air M3",
        category=category,
        brand=brand,
        price=999.99,
        stock=5,
    )

@pytest.fixture
def cart(user):
    return Cart.objects.create(user=user)

@pytest.fixture
def cart_item(cart, product):
    return baker.make(
        "cart.CartItem",
        cart=cart,
        product=product,
        quantity=1,
        price_at_time=product.price
    )

@pytest.fixture
def cart_with_items(cart, product):
    baker.make(
        "cart.CartItem",
        cart=cart,
        product=product,
        quantity=2,
        price_at_time=product.price
    )
    # Создадим еще один продукт и добавим его
    other_product = baker.make(
        "catalog.Product",
        category=product.category,
        brand=product.brand,
        price=50.00,
        stock=10
    )
    baker.make(
        "cart.CartItem",
        cart=cart,
        product=other_product,
        quantity=1,
        price_at_time=other_product.price
    )
    return cart
