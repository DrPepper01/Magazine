"""Integration-тесты для edge cases с удаленными товарами."""
import pytest
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from model_bakery import baker

from apps.cart.models import Cart, CartItem, CartStatus
from apps.cart.services.cart_dto_mapper import cart_to_dto
from apps.cart.services import add_item_to_cart
from apps.cart.dtos import AddItemInDTO
from apps.catalog.models import Product


@pytest.mark.django_db
class TestDeletedProductsEdgeCases:
    """Тесты для корректной обработки удаленных товаров."""
    
    def test_cart_to_dto_handles_deleted_product(self, user, category, brand):
        """cart_to_dto должна корректно обрабатывать CartItem с удаленным товаром."""
        # Создаем товар и корзину с этим товаром
        product = baker.make(
            "catalog.Product",
            name="Test Product",
            category=category,
            brand=brand,
            price=100.00,
            stock=5
        )
        
        cart = baker.make(Cart, user=user, status=CartStatus.ACTIVE)
        cart_item = baker.make(
            CartItem,
            cart=cart,
            product=product,
            quantity=2,
            price_at_time=product.price
        )
        
        # Удаляем товар из каталога (в реальности product становится NULL из-за SET_NULL)
        product_id = product.id
        product.delete()
        
        # Обновляем cart_item так, чтобы product стал NULL
        cart_item.product = None
        cart_item.save()
        
        # Получаем доменную сущность корзины
        from apps.cart.repos.factory import get_cart_repo
        repo = get_cart_repo()
        domain_cart = repo.get_cart(cart.id)
        
        # Конвертируем в DTO
        cart_dto = cart_to_dto(domain_cart)
        
        # Проверяем что DTO корректно обрабатывает удаленный товар
        assert len(cart_dto.items) == 1
        
        item_dto = cart_dto.items[0]
        assert item_dto.product_id is None
        assert item_dto.is_product_available is False
        assert item_dto.quantity == 2
        assert item_dto.price == 100.00
        
        # Проверяем что общая сумма корзины правильно рассчитывается
        # Даже для удаленных товаров должна сохраняться цена на момент добавления
        assert cart_dto.total_sum == 200.00
        
    def test_api_response_for_cart_with_deleted_product(self, user, category, brand):
        """API должно корректно возвращать корзину с удаленными товарами."""
        client = APIClient()
        client.force_authenticate(user=user)
        
        # Создаем товар и добавляем в корзину
        product = baker.make(
            "catalog.Product",
            name="Test Product",
            category=category,
            brand=brand,
            price=50.00,
            stock=10
        )
        
        cart = baker.make(Cart, user=user, status=CartStatus.ACTIVE)
        cart_item = baker.make(
            CartItem,
            cart=cart,
            product=product,
            quantity=1,
            price_at_time=product.price
        )
        
        # Удаляем товар и обновляем cart_item
        product.delete()
        cart_item.product = None
        cart_item.save()
        
        # Делаем запрос к API для получения корзины
        url = reverse('cart-detail')  # Предполагается что есть такой URL
        response = client.get(url, {'cart_id': cart.id})
        
        # Проверяем успешный ответ
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        
        # Проверяем структуру ответа
        assert 'items' in data
        assert len(data['items']) == 1
        
        item = data['items'][0]
        assert item['product_id'] is None
        assert item['quantity'] == 1
        assert item['price'] == 50.00
        
        # Проверяем общую сумму
        assert data['total_sum'] == 50.00
        
    def test_add_item_after_product_deletion(self, user, category, brand):
        """Тест попытки добавить товар, который был удален во время операции."""
        # Создаем товар
        product = baker.make(
            "catalog.Product",
            name="Test Product",
            category=category,
            brand=brand,
            price=75.00,
            stock=3
        )
        
        # Создаем корзину
        cart = baker.make(Cart, user=user, status=CartStatus.ACTIVE)
        
        # Удаляем товар из каталога
        product_id = product.id
        product.delete()
        
        # Пытаемся добавить удаленный товар в корзину
        dto = AddItemInDTO(
            cart_id=cart.id,
            product_id=product_id,
            quantity=1,
            user_id=user.id,
            session_key=None
        )
        
        # Должно вызвать исключение ProductNotFoundError
        from apps.cart.exceptions import ProductNotFoundError
        
        with pytest.raises(ProductNotFoundError):
            add_item_to_cart.handle(dto)
            
    def test_cart_with_mixed_products(self, user, category, brand):
        """Тест корзины со смешанными товарами (доступные и удаленные)."""
        # Создаем два товара
        product1 = baker.make(
            "catalog.Product",
            name="Available Product",
            category=category,
            brand=brand,
            price=100.00,
            stock=5
        )
        
        product2 = baker.make(
            "catalog.Product",
            name="To Be Deleted Product",
            category=category,
            brand=brand,
            price=200.00,
            stock=3
        )
        
        # Создаем корзину с обоими товарами
        cart = baker.make(Cart, user=user, status=CartStatus.ACTIVE)
        
        cart_item1 = baker.make(
            CartItem,
            cart=cart,
            product=product1,
            quantity=1,
            price_at_time=product1.price
        )
        
        cart_item2 = baker.make(
            CartItem,
            cart=cart,
            product=product2,
            quantity=2,
            price_at_time=product2.price
        )
        
        # Удаляем второй товар
        product2.delete()
        cart_item2.product = None
        cart_item2.save()
        
        # Получаем доменную сущность корзины
        from apps.cart.repos.factory import get_cart_repo
        repo = get_cart_repo()
        domain_cart = repo.get_cart(cart.id)
        
        # Конвертируем в DTO
        cart_dto = cart_to_dto(domain_cart)
        
        # Проверяем что оба товара присутствуют
        assert len(cart_dto.items) == 2
        
        # Находим товары по product_id
        available_item = next(item for item in cart_dto.items if item.product_id == product1.id)
        deleted_item = next(item for item in cart_dto.items if item.product_id is None)
        
        # Проверяем доступный товар
        assert available_item.is_product_available is True
        assert available_item.quantity == 1
        assert available_item.price == 100.00
        
        # Проверяем удаленный товар
        assert deleted_item.is_product_available is False
        assert deleted_item.quantity == 2
        assert deleted_item.price == 200.00
        
        # Проверяем общую сумму (должна включать оба товара)
        expected_total = (1 * 100.00) + (2 * 200.00)
        assert cart_dto.total_sum == expected_total
        
    def test_api_add_item_to_cart_with_deleted_product(self, user):
        """API тест: попытка добавить удаленный товар через API."""
        client = APIClient()
        client.force_authenticate(user=user)
        
        # Используем несуществующий ID товара (симулируем удаленный товар)
        non_existent_product_id = 99999
        
        url = reverse('cart-items')  # Предполагается URL для добавления товаров
        data = {
            'product_id': non_existent_product_id,
            'quantity': 1
        }
        
        response = client.post(url, data, format='json')
        
        # Должен вернуться 404 Not Found
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        response_data = response.json()
        assert 'error' in response_data
        
    def test_cart_cleanup_preserves_deleted_product_items(self, user, category, brand):
        """Очистка корзин не должна влиять на позиции с удаленными товарами."""
        # Создаем товар и корзину
        product = baker.make(
            "catalog.Product",
            name="Test Product",
            category=category,
            brand=brand,
            price=150.00,
            stock=2
        )
        
        cart = baker.make(Cart, user=user, status=CartStatus.ACTIVE)
        cart_item = baker.make(
            CartItem,
            cart=cart,
            product=product,
            quantity=1,
            price_at_time=product.price
        )
        
        # Удаляем товар
        product.delete()
        cart_item.product = None
        cart_item.save()
        
        # Проверяем что CartItem все еще существует
        assert CartItem.objects.filter(id=cart_item.id).exists()
        
        # Получаем корзину через сервис
        from apps.cart.repos.factory import get_cart_repo
        repo = get_cart_repo()
        domain_cart = repo.get_cart(cart.id)
        
        # Корзина должна содержать позицию, даже с удаленным товаром
        assert len(domain_cart.items) == 1
        assert domain_cart.items[0].product_id is None
        assert domain_cart.items[0].is_product_available is False
