import pytest
from rest_framework.test import APIClient
from rest_framework import status
from django.urls import reverse
from web_app.apps.cart.models import Cart, CartItem

pytestmark = pytest.mark.django_db

@pytest.fixture
def api_client():
    return APIClient()

class TestCartDetailView:
    """Тесты API endpoint'а для получения корзины"""

    def test_get_cart_anonymous(self, api_client):
        """Тест получения корзины для анонимного пользователя"""
        response = api_client.get(reverse('cart-detail'))
        assert response.status_code == status.HTTP_200_OK
        assert 'id' in response.data
        assert 'items' in response.data

    def test_get_cart_authenticated(self, api_client, user):
        """Тест получения корзины для авторизованного пользователя"""
        api_client.force_authenticate(user=user)
        response = api_client.get(reverse('cart-detail'))
        assert response.status_code == status.HTTP_200_OK
        assert response.data['owner'] == user.id

    def test_get_cart_with_items(self, api_client, cart_with_items):
        """Тест получения корзины с товарами"""
        response = api_client.get(
            reverse('cart-detail'),
            {'cart_id': cart_with_items.id}
        )
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['items']) > 0

class TestCartItemView:
    """Тесты API endpoint'ов для работы с товарами в корзине"""

    @pytest.mark.parametrize("quantity", [1, 5, 10])
    def test_add_item_success(self, api_client, product, quantity):
        """Параметризованный тест успешного добавления товара"""
        response = api_client.post(
            reverse('cart-items'),
            {
                'product_id': product.id,
                'quantity': quantity
            }
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['items'][0]['quantity'] == quantity

    @pytest.mark.parametrize("invalid_data,expected_error", [
        (
            {'quantity': 1},
            {'product_id': ['This field is required.']}
        ),
        (
            {'product_id': 1, 'quantity': 0},
            {'quantity': ['Ensure this value is greater than or equal to 1.']}
        ),
        (
            {'product_id': 999999, 'quantity': 1},
            {'error': 'Product not found'}
        ),
    ])
    def test_add_item_validation(self, api_client, invalid_data, expected_error):
        """Параметризованный тест валидации входных данных"""
        response = api_client.post(reverse('cart-items'), invalid_data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        for key, value in expected_error.items():
            assert key in response.data

    def test_update_item_quantity(self, api_client, cart_with_items, product):
        """Тест обновления количества товара"""
        response = api_client.patch(
            reverse('cart-item-detail', args=[product.id]),
            {
                'cart_id': cart_with_items.id,
                'quantity': 5
            }
        )
        assert response.status_code == status.HTTP_200_OK
        assert any(item['quantity'] == 5 for item in response.data['items'])

    def test_remove_item(self, api_client, cart_with_items, product):
        """Тест удаления товара из корзины"""
        response = api_client.delete(
            reverse('cart-item-detail', args=[product.id]),
            {'cart_id': cart_with_items.id}
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_add_item_exceeds_stock(self, api_client, product):
        """Тест добавления товара в количестве, превышающем остаток"""
        response = api_client.post(
            reverse('cart-items'),
            {
                'product_id': product.id,
                'quantity': product.stock + 1
            }
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
        assert 'available in stock' in response.data['error']

    def test_add_item_inactive_product(self, api_client, product):
        """Тест добавления неактивного товара"""
        # Деактивируем товар
        product.is_active = False
        product.save()

        response = api_client.post(
            reverse('cart-items'),
            {
                'product_id': product.id,
                'quantity': 1
            }
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
        assert 'not available' in response.data['error'].lower() 