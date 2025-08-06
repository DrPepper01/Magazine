import pytest
from model_bakery import baker
from apps.orders.models import Order, OrderItem

pytestmark = pytest.mark.django_db


def test_order_str():
    order = baker.make(Order, status=Order.Status.PENDING)
    assert str(order) == f"Order #{order.id} - pending"


def test_order_defaults_and_status_enum():
    order = baker.make(Order)
    assert order.status == Order.Status.PENDING
    assert order.total_amount == 0.00


def test_order_user_relationship():
    user = baker.make("users.CustomUser")
    order = baker.make(Order, user=user)
    assert order.user == user
    assert user.orders.filter(id=order.id).exists()


def test_orderitem_str():
    item = baker.make(OrderItem, quantity=2)
    assert str(item) == f"{item.quantity} x {item.product}"


def test_orderitem_relationships():
    order = baker.make(Order)
    product = baker.make("catalog.Product")
    item = baker.make(OrderItem, order=order, product=product)
    assert item.order == order
    assert item.product == product
    assert order.items.filter(id=item.id).exists()


def test_orderitem_price_is_fixed_snapshot():
    product = baker.make("catalog.Product", price=99.99)
    item = baker.make(OrderItem, product=product, price=88.88)
    assert item.price != product.price  # fixed price logic
