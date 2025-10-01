"""Integration-тесты для прав доступа к заказам."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from model_bakery import baker

from apps.orders.models import Order, OrderStatus
from apps.orders.services.get_order import GetOrderService, OrderNotFoundError
from apps.orders.dtos import GetOrderInDTO


@pytest.mark.django_db
class TestOrderAccessControl:
    """Тесты контроля доступа к заказам."""
    
    def setup_method(self):
        """Настройка для каждого теста."""
        self.client = APIClient()
        
    def test_user_cannot_access_other_user_order_by_id(self, user, category, brand):
        """Пользователь А не может получить доступ к заказу пользователя Б по ID."""
        # Создаем второго пользователя
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user_b = User.objects.create_user(
            username="user_b",
            email="userb@example.com",
            password="password123"
        )
        
        # Создаем товар и заказ для пользователя Б
        product = baker.make(
            "catalog.Product",
            name="Test Product",
            category=category,
            brand=brand,
            price=100.00,
            stock=5
        )
        
        order = baker.make(
            Order,
            user=user_b,
            status=OrderStatus.PENDING,
            total_amount=100.00
        )
        
        # Пользователь А пытается получить заказ пользователя Б через сервис
        service = GetOrderService()
        dto = GetOrderInDTO(
            order_id=order.id,
            user_id=user.id  # Пользователь А пытается получить доступ
        )
        
        # Должно вызвать исключение OrderNotFoundError
        with pytest.raises(OrderNotFoundError, match="Order not found"):
            service.execute(dto)
            
    def test_user_cannot_access_other_user_order_by_number(self, user, category, brand):
        """Пользователь А не может получить доступ к заказу пользователя Б по номеру."""
        # Создаем второго пользователя  
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user_b = User.objects.create_user(
            username="user_b2",
            email="userb2@example.com",
            password="password123"
        )
        
        # Создаем заказ для пользователя Б
        order = baker.make(
            Order,
            user=user_b,
            status=OrderStatus.PENDING,
            total_amount=200.00,
            order_number="ORD-12345"
        )
        
        # Пользователь А пытается получить заказ по номеру
        service = GetOrderService()
        dto = GetOrderInDTO(
            order_number="ORD-12345",
            user_id=user.id  # Пользователь А
        )
        
        # Должно вызвать исключение
        with pytest.raises(OrderNotFoundError, match="Order not found"):
            service.execute(dto)
            
    def test_user_can_access_own_order_by_id(self, user, category, brand):
        """Пользователь может получить доступ к своему заказу по ID."""
        # Создаем заказ для пользователя
        order = baker.make(
            Order,
            user=user,
            status=OrderStatus.PENDING,
            total_amount=150.00
        )
        
        # Пользователь получает свой заказ
        service = GetOrderService()
        dto = GetOrderInDTO(
            order_id=order.id,
            user_id=user.id
        )
        
        # Должно быть успешно
        result = service.execute(dto)
        assert result.id == order.id
        assert result.user_id == user.id
        
    def test_user_can_access_own_order_by_number(self, user):
        """Пользователь может получить доступ к своему заказу по номеру."""
        # Создаем заказ для пользователя
        order = baker.make(
            Order,
            user=user,
            status=OrderStatus.COMPLETED,
            total_amount=300.00,
            order_number="ORD-67890"
        )
        
        # Пользователь получает свой заказ по номеру
        service = GetOrderService()
        dto = GetOrderInDTO(
            order_number="ORD-67890",
            user_id=user.id
        )
        
        # Должно быть успешно
        result = service.execute(dto)
        assert result.order_number == "ORD-67890"
        assert result.user_id == user.id
        
    def test_anonymous_access_without_user_id_works(self, user):
        """Доступ без указания user_id должен работать (для админов/системы)."""
        # Создаем заказ
        order = baker.make(
            Order,
            user=user,
            status=OrderStatus.SHIPPED,
            total_amount=250.00
        )
        
        # Получаем заказ без проверки user_id (системный доступ)
        service = GetOrderService()
        dto = GetOrderInDTO(
            order_id=order.id,
            user_id=None  # Без проверки прав доступа
        )
        
        # Должно быть успешно
        result = service.execute(dto)
        assert result.id == order.id
        assert result.user_id == user.id
        
    def test_nonexistent_order_returns_not_found(self, user):
        """Запрос несуществующего заказа должен вернуть OrderNotFoundError."""
        service = GetOrderService()
        dto = GetOrderInDTO(
            order_id=99999,  # Несуществующий ID
            user_id=user.id
        )
        
        with pytest.raises(OrderNotFoundError, match="Order not found"):
            service.execute(dto)
            
    def test_error_message_does_not_reveal_order_existence(self, user):
        """Сообщение об ошибке не должно раскрывать существование чужого заказа."""
        # Создаем второго пользователя и его заказ
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user_b = User.objects.create_user(
            username="user_b3",
            email="userb3@example.com",
            password="password123"
        )
        
        existing_order = baker.make(
            Order,
            user=user_b,
            status=OrderStatus.PENDING,
            total_amount=100.00
        )
        
        service = GetOrderService()
        
        # Случай 1: Пользователь А пытается получить существующий заказ пользователя Б
        dto_existing = GetOrderInDTO(
            order_id=existing_order.id,
            user_id=user.id
        )
        
        # Случай 2: Пользователь А пытается получить несуществующий заказ
        dto_nonexistent = GetOrderInDTO(
            order_id=99999,
            user_id=user.id
        )
        
        # Оба случая должны давать одинаковое сообщение об ошибке
        with pytest.raises(OrderNotFoundError) as exc_existing:
            service.execute(dto_existing)
            
        with pytest.raises(OrderNotFoundError) as exc_nonexistent:
            service.execute(dto_nonexistent)
            
        # Сообщения должны быть идентичными
        assert str(exc_existing.value) == str(exc_nonexistent.value)
        assert str(exc_existing.value) == "Order not found"


@pytest.mark.django_db
class TestOrderAPIAccessControl:
    """Тесты контроля доступа через API endpoints."""
    
    def setup_method(self):
        """Настройка для каждого теста."""
        self.client = APIClient()
        
    @pytest.mark.skip(reason="API endpoints not implemented yet")
    def test_api_user_cannot_access_other_user_order(self, user):
        """API тест: пользователь А не может получить заказ пользователя Б."""
        # Создаем второго пользователя и его заказ
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user_b = User.objects.create_user(
            username="user_b_api",
            email="userbapi@example.com",
            password="password123"
        )
        
        order = baker.make(
            Order,
            user=user_b,
            status=OrderStatus.PENDING,
            total_amount=100.00
        )
        
        # Аутентифицируемся как пользователь А
        self.client.force_authenticate(user=user)
        
        # Пытаемся получить заказ пользователя Б
        url = reverse('order-detail', kwargs={'order_id': order.id})
        response = self.client.get(url)
        
        # Должен вернуться 404 Not Found (а не 403 Forbidden)
        # чтобы не раскрывать существование заказа
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        response_data = response.json()
        assert 'error' in response_data
        assert 'not found' in response_data['error'].lower()
        
    @pytest.mark.skip(reason="API endpoints not implemented yet")  
    def test_api_user_can_access_own_order(self, user):
        """API тест: пользователь может получить свой заказ."""
        # Создаем заказ для пользователя
        order = baker.make(
            Order,
            user=user,
            status=OrderStatus.COMPLETED,
            total_amount=200.00
        )
        
        # Аутентифицируемся как владелец заказа
        self.client.force_authenticate(user=user)
        
        # Получаем свой заказ
        url = reverse('order-detail', kwargs={'order_id': order.id})
        response = self.client.get(url)
        
        # Должен быть успешный ответ
        assert response.status_code == status.HTTP_200_OK
        
        response_data = response.json()
        assert response_data['id'] == order.id
        assert response_data['user_id'] == user.id
        
    @pytest.mark.skip(reason="API endpoints not implemented yet")
    def test_api_unauthenticated_access_denied(self):
        """API тест: неаутентифицированный доступ должен быть запрещен."""
        # Создаем заказ
        order = baker.make(Order, status=OrderStatus.PENDING)
        
        # Пытаемся получить заказ без аутентификации
        url = reverse('order-detail', kwargs={'order_id': order.id})
        response = self.client.get(url)
        
        # Должен вернуться 401 Unauthorized
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
    @pytest.mark.skip(reason="API endpoints not implemented yet")
    def test_api_list_orders_shows_only_user_orders(self, user):
        """API тест: список заказов показывает только заказы текущего пользователя."""
        # Создаем второго пользователя
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user_b = User.objects.create_user(
            username="user_b_list",
            email="userblist@example.com",
            password="password123"
        )
        
        # Создаем заказы для обоих пользователей
        user_order1 = baker.make(Order, user=user, status=OrderStatus.PENDING)
        user_order2 = baker.make(Order, user=user, status=OrderStatus.COMPLETED)
        other_user_order = baker.make(Order, user=user_b, status=OrderStatus.SHIPPED)
        
        # Аутентифицируемся как пользователь А
        self.client.force_authenticate(user=user)
        
        # Получаем список заказов
        url = reverse('orders-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        
        response_data = response.json()
        
        # Должны быть только заказы текущего пользователя
        order_ids = [order['id'] for order in response_data['results']]
        assert user_order1.id in order_ids
        assert user_order2.id in order_ids
        assert other_user_order.id not in order_ids
        
        # Проверяем что все заказы принадлежат текущему пользователю
        for order_data in response_data['results']:
            assert order_data['user_id'] == user.id


@pytest.mark.django_db
class TestOrderAccessControlEdgeCases:
    """Тесты edge cases для контроля доступа к заказам."""
    
    def test_deleted_user_order_access(self, user):
        """Тест доступа к заказу удаленного пользователя."""
        # Создаем заказ
        order = baker.make(
            Order,
            user=user,
            status=OrderStatus.COMPLETED,
            total_amount=150.00
        )
        
        # Сохраняем ID пользователя
        user_id = user.id
        
        # Удаляем пользователя
        user.delete()
        
        # Пытаемся получить заказ по ID удаленного пользователя
        service = GetOrderService()
        dto = GetOrderInDTO(
            order_id=order.id,
            user_id=user_id
        )
        
        # Должно вызвать OrderNotFoundError, так как пользователь не существует
        with pytest.raises(OrderNotFoundError):
            service.execute(dto)
            
    def test_order_with_null_user_access(self):
        """Тест доступа к заказу без пользователя (системный заказ)."""
        # Создаем заказ без привязки к пользователю
        order = baker.make(
            Order,
            user=None,  # Системный заказ
            status=OrderStatus.PENDING,
            total_amount=100.00
        )
        
        # Получаем заказ без указания user_id
        service = GetOrderService()
        dto = GetOrderInDTO(
            order_id=order.id,
            user_id=None
        )
        
        # Должно быть успешно
        result = service.execute(dto)
        assert result.id == order.id
        assert result.user_id is None
        
    def test_user_access_to_null_user_order(self, user):
        """Пользователь не может получить доступ к системному заказу."""
        # Создаем системный заказ
        order = baker.make(
            Order,
            user=None,
            status=OrderStatus.PENDING,
            total_amount=100.00
        )
        
        # Пользователь пытается получить системный заказ
        service = GetOrderService()
        dto = GetOrderInDTO(
            order_id=order.id,
            user_id=user.id
        )
        
        # Должно вызвать OrderNotFoundError
        with pytest.raises(OrderNotFoundError):
            service.execute(dto)
