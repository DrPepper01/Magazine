import pytest
from apps.cart.serializers import (
    CartOutSerializer,
    CartItemOutSerializer
)

# DRF input serializers removed - validation now handled by Pydantic
# These tests are covered in test_pydantic_validation.py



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