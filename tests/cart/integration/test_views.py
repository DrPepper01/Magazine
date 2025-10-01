import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from apps.cart.models import Cart, CartItem

pytestmark = pytest.mark.django_db

@pytest.fixture
def api_client():
    return APIClient()

class TestCartDetailView:
    def test_get_cart_anonymous(self, api_client):
        response = api_client.get(reverse('cart-detail'))
        assert response.status_code == status.HTTP_200_OK
        assert 'id' in response.data

    def test_get_cart_authenticated(self, api_client, user):
        api_client.force_authenticate(user=user)
        response = api_client.get(reverse('cart-detail'))
        assert response.status_code == status.HTTP_200_OK
        assert response.data['owner'] == user.id

    def test_get_cart_with_items(self, api_client, cart_with_items):
        response = api_client.get(reverse('cart-detail', kwargs={'pk': cart_with_items.id}))
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['items']) == 2

class TestCartItemView:
    def test_add_item_success(self, api_client, cart, product):
        url = reverse('cart-items')
        data = {'product_id': product.id, 'quantity': 2, 'cart_id': cart.id}
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert len(response.data['items']) == 1
        assert response.data['items'][0]['quantity'] == 2

    def test_update_item_quantity(self, api_client, cart_item):
        url = reverse('cart-item-detail', kwargs={'product_id': cart_item.product.id})
        data = {'quantity': 5, 'cart_id': cart_item.cart.id}
        response = api_client.patch(url, data)
        assert response.status_code == status.HTTP_200_OK
        # Проверяем, что количество обновилось
        updated_item = next(item for item in response.data['items'] if item['product_id'] == cart_item.product.id)
        assert updated_item['quantity'] == 5

    def test_remove_item(self, api_client, cart_with_items, product):
        item_to_remove = cart_with_items.items.get(product=product)
        url = reverse('cart-item-detail', kwargs={'product_id': item_to_remove.product.id})
        data = {'cart_id': cart_with_items.id}
        response = api_client.delete(url, data)
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not CartItem.objects.filter(id=item_to_remove.id).exists() 