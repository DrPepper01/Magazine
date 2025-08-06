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
