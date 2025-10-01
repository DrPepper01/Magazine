import pytest
from apps.cart.serializers import (
    AddItemInSerializer,
    UpdateItemInSerializer,
    GetCartInSerializer,
    CartOutSerializer,
    CartItemOutSerializer
)

@pytest.mark.parametrize("data,is_valid,errors", [
    (
        {"product_id": 1, "quantity": 5},
        True,
        None
    ),
    (
        {"product_id": 1, "quantity": 5, "cart_id": 1},
        True,
        None
    ),
    (
        {"product_id": 1, "cart_id": 1},  # quantity defaults to 1
        True,
        None
    ),
    (
        {"product_id": -1, "quantity": 5},
        False,
        {"product_id": ["Ensure this value is greater than or equal to 1."]}
    ),
    (
        {"product_id": 1, "quantity": 0},
        False,
        {"quantity": ["Ensure this value is greater than or equal to 1."]}
    ),
    (
        {"quantity": 5},  # missing product_id
        False,
        {"product_id": ["This field is required."]}
    ),
])
def test_add_item_serializer(data, is_valid, errors):
    """Параметризованный тест валидации AddItemInSerializer"""
    serializer = AddItemInSerializer(data=data)
    assert serializer.is_valid() == is_valid
    if not is_valid:
        assert serializer.errors == errors

@pytest.mark.parametrize("data,is_valid,errors", [
    (
        {"quantity": 5},
        True,
        None
    ),
    (
        {"quantity": 5, "cart_id": 1},
        True,
        None
    ),
    (
        {"quantity": -1},
        False,
        {"quantity": ["Ensure this value is greater than or equal to 0."]}
    ),
    (
        {},  # missing quantity
        False,
        {"quantity": ["This field is required."]}
    ),
])
def test_update_item_serializer(data, is_valid, errors):
    """Параметризованный тест валидации UpdateItemInSerializer"""
    serializer = UpdateItemInSerializer(data=data)
    assert serializer.is_valid() == is_valid
    if not is_valid:
        assert serializer.errors == errors

def test_get_cart_serializer():
    """Тест сериализатора для получения корзины"""
    # Тест с cart_id
    serializer = GetCartInSerializer(data={"cart_id": 1})
    assert serializer.is_valid()
    
    # Тест без cart_id
    serializer = GetCartInSerializer(data={})
    assert serializer.is_valid()

def test_cart_item_out_serializer(cart_item):
    """Тест сериализации позиции корзины"""
    serializer = CartItemOutSerializer(cart_item)
    assert serializer.data == {
        'id': cart_item.id,
        'product_id': cart_item.product.id,
        'quantity': cart_item.quantity,
        'price': float(cart_item.product.price)
    }

def test_cart_out_serializer(cart_with_items):
    """Тест сериализации корзины с товарами"""
    serializer = CartOutSerializer(cart_with_items)
    data = serializer.data
    
    assert 'id' in data
    assert 'owner' in data
    assert 'session_key' in data
    assert 'created_at' in data
    assert 'total_sum' in data
    assert 'items' in data
    assert isinstance(data['items'], list)
    assert len(data['items']) > 0 