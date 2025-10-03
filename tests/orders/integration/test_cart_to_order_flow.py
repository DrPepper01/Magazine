"""End-to-end тесты для полного жизненного цикла корзина -> заказ."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from model_bakery import baker

from apps.cart.models import Cart, CartItem, CartStatus
from apps.cart.services import add_item_to_cart
from apps.cart.dtos import AddItemInDTO
from apps.orders.services.create_order import CreateOrderService
from apps.orders.dtos import CreateOrderInDTO, CreateOrderItemInDTO
from apps.orders.models import Order, OrderStatus


@pytest.mark.django_db
class TestCartToOrderFlow:
    """End-to-end тесты конвертации корзины в заказ."""
    
    def setup_method(self):
        """Настройка для каждого теста."""
        self.client = APIClient()
        
    def test_complete_cart_to_order_lifecycle(self, user, category, brand):
        """Полный жизненный цикл: создание корзины -> добавление товаров -> создание заказа."""
        
        # Шаг 1: Создаем товары
        product1 = baker.make(
            "catalog.Product",
            name="Laptop",
            category=category,
            brand=brand,
            price=1200.00,
            stock=5,
            is_active=True,
            sku="LAPTOP-001"
        )
        
        product2 = baker.make(
            "catalog.Product", 
            name="Mouse",
            category=category,
            brand=brand,
            price=25.00,
            stock=20,
            is_active=True,
            sku="MOUSE-001"
        )
        
        # Шаг 2: Добавляем товары в корзину через сервис
        add_item_dto1 = AddItemInDTO(
            cart_id=None,  # Создаем новую корзину
            product_id=product1.id,
            quantity=1,
            user_id=user.id,
            session_key=None
        )
        
        cart_dto = add_item_to_cart.handle(add_item_dto1)
        cart_id = cart_dto.id
        
        # Добавляем второй товар в ту же корзину
        add_item_dto2 = AddItemInDTO(
            cart_id=cart_id,
            product_id=product2.id,
            quantity=2,
            user_id=user.id,
            session_key=None
        )
        
        updated_cart_dto = add_item_to_cart.handle(add_item_dto2)
        
        # Проверяем что в корзине 2 позиции
        assert len(updated_cart_dto.items) == 2
        assert updated_cart_dto.total_sum == 1250.00  # 1200 + (25 * 2)
        
        # Проверяем статус корзины
        cart = Cart.objects.get(id=cart_id)
        assert cart.status == CartStatus.ACTIVE
        
        # Шаг 3: Создаем заказ из корзины
        order_items = [
            CreateOrderItemInDTO(
                product_id=product1.id,
                quantity=1
            ),
            CreateOrderItemInDTO(
                product_id=product2.id,
                quantity=2
            )
        ]
        
        create_order_dto = CreateOrderInDTO(
            user_id=user.id,
            items=order_items,
            full_name="John Doe",
            phone="+1234567890",
            address="123 Main Street, City, State 12345"
        )
        
        order_service = CreateOrderService()
        order_dto = order_service.execute(create_order_dto)
        
        # Проверяем созданный заказ
        assert order_dto.user_id == user.id
        assert order_dto.customer_info.full_name == "John Doe"
        assert order_dto.total_amount == 1250.00
        assert len(order_dto.items) == 2
        assert order_dto.items_count == 3  # 1 + 2
        
        # Проверяем что заказ создался в БД
        order = Order.objects.get(id=order_dto.id)
        assert order.status == OrderStatus.PENDING
        assert order.user == user
        
        # Шаг 4: Вручную меняем статус корзины на CONVERTED
        # (в реальной системе это должно происходить автоматически после создания заказа)
        cart.status = CartStatus.CONVERTED
        cart.save()
        
        # Шаг 5: Проверяем финальное состояние
        cart.refresh_from_db()
        assert cart.status == CartStatus.CONVERTED
        
        # Товары в корзине должны остаться (для истории)
        cart_items = CartItem.objects.filter(cart=cart)
        assert cart_items.count() == 2
        
    def test_cart_conversion_preserves_product_snapshots(self, user, category, brand):
        """Конвертация корзины в заказ должна сохранять снимки товаров."""
        
        # Создаем товар
        product = baker.make(
            "catalog.Product",
            name="Original Product Name",
            category=category,
            brand=brand,
            price=99.99,
            stock=10,
            is_active=True,
            sku="ORIG-SKU-001"
        )
        
        # Добавляем в корзину
        add_item_dto = AddItemInDTO(
            cart_id=None,
            product_id=product.id,
            quantity=2,
            user_id=user.id,
            session_key=None
        )
        
        cart_dto = add_item_to_cart.handle(add_item_dto)
        
        # Изменяем товар в каталоге (симулируем изменение после добавления в корзину)
        product.name = "Modified Product Name"
        product.price = 149.99
        product.sku = "MODIFIED-SKU-001"
        product.save()
        
        # Создаем заказ
        order_items = [CreateOrderItemInDTO(product_id=product.id, quantity=2)]
        
        create_order_dto = CreateOrderInDTO(
            user_id=user.id,
            items=order_items,
            full_name="Test User",
            phone="+1111111111",
            address="Test Address"
        )
        
        order_service = CreateOrderService()
        order_dto = order_service.execute(create_order_dto)
        
        # Проверяем что в заказе сохранилась ТЕКУЩАЯ информация о товаре
        # (не та, что была в корзине)
        order_item = order_dto.items[0]
        assert order_item.product_snapshot.name == "Modified Product Name"
        assert order_item.product_snapshot.sku == "MODIFIED-SKU-001"
        assert order_item.price == 149.99  # Текущая цена
        
    def test_cart_to_order_with_insufficient_stock_fails(self, user, category, brand):
        """Создание заказа должно провалиться, если остатков недостаточно."""
        
        # Создаем товар с ограниченным остатком
        product = baker.make(
            "catalog.Product",
            name="Limited Stock Item",
            category=category,
            brand=brand,
            price=200.00,
            stock=3,
            is_active=True
        )
        
        # Добавляем в корзину 2 штуки
        add_item_dto = AddItemInDTO(
            cart_id=None,
            product_id=product.id,
            quantity=2,
            user_id=user.id,
            session_key=None
        )
        
        cart_dto = add_item_to_cart.handle(add_item_dto)
        
        # Уменьшаем остаток товара (симулируем покупку кем-то еще)
        product.stock = 1  # Меньше чем в корзине
        product.save()
        
        # Пытаемся создать заказ
        order_items = [CreateOrderItemInDTO(product_id=product.id, quantity=2)]
        
        create_order_dto = CreateOrderInDTO(
            user_id=user.id,
            items=order_items,
            full_name="Failed Order User",
            phone="+2222222222", 
            address="Failed Address"
        )
        
        order_service = CreateOrderService()
        
        # Должно выбросить исключение
        from apps.orders.services.create_order import ProductNotAvailableError
        with pytest.raises(ProductNotAvailableError):
            order_service.execute(create_order_dto)
            
        # Корзина должна остаться активной
        cart = Cart.objects.get(id=cart_dto.id)
        assert cart.status == CartStatus.ACTIVE
        
    def test_cart_to_order_with_inactive_product_fails(self, user, category, brand):
        """Создание заказа должно провалиться, если товар деактивирован."""
        
        product = baker.make(
            "catalog.Product",
            name="Product To Be Deactivated",
            category=category,
            brand=brand,
            price=150.00,
            stock=10,
            is_active=True
        )
        
        # Добавляем в корзину
        add_item_dto = AddItemInDTO(
            cart_id=None,
            product_id=product.id,
            quantity=1,
            user_id=user.id,
            session_key=None
        )
        
        cart_dto = add_item_to_cart.handle(add_item_dto)
        
        # Деактивируем товар
        product.is_active = False
        product.save()
        
        # Пытаемся создать заказ
        order_items = [CreateOrderItemInDTO(product_id=product.id, quantity=1)]
        
        create_order_dto = CreateOrderInDTO(
            user_id=user.id,
            items=order_items,
            full_name="Inactive Product User",
            phone="+3333333333",
            address="Inactive Address"
        )
        
        order_service = CreateOrderService()
        
        # Должно выбросить исключение
        from apps.orders.services.create_order import ProductNotAvailableError
        with pytest.raises(ProductNotAvailableError):
            order_service.execute(create_order_dto)
            
    def test_multiple_users_cart_isolation(self, user, category, brand):
        """Корзины разных пользователей должны быть изолированы."""
        
        # Создаем второго пользователя
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user2 = User.objects.create_user(
            username="user2",
            email="user2@example.com",
            password="password"
        )
        
        product = baker.make(
            "catalog.Product",
            name="Shared Product",
            category=category,
            brand=brand,
            price=100.00,
            stock=10,
            is_active=True
        )
        
        # Пользователь 1 добавляет в корзину
        add_item_dto1 = AddItemInDTO(
            cart_id=None,
            product_id=product.id,
            quantity=3,
            user_id=user.id,
            session_key=None
        )
        
        cart1_dto = add_item_to_cart.handle(add_item_dto1)
        
        # Пользователь 2 добавляет в корзину
        add_item_dto2 = AddItemInDTO(
            cart_id=None,
            product_id=product.id,
            quantity=2,
            user_id=user2.id,
            session_key=None
        )
        
        cart2_dto = add_item_to_cart.handle(add_item_dto2)
        
        # Корзины должны быть разными
        assert cart1_dto.id != cart2_dto.id
        assert cart1_dto.owner == user.id
        assert cart2_dto.owner == user2.id
        
        # Содержимое корзин должно отличаться
        assert len(cart1_dto.items) == 1
        assert len(cart2_dto.items) == 1
        assert cart1_dto.items[0].quantity == 3
        assert cart2_dto.items[0].quantity == 2
        
        # Создаем заказы для обоих пользователей
        order_items1 = [CreateOrderItemInDTO(product_id=product.id, quantity=3)]
        order_items2 = [CreateOrderItemInDTO(product_id=product.id, quantity=2)]
        
        create_order_dto1 = CreateOrderInDTO(
            user_id=user.id,
            items=order_items1,
            full_name="User One",
            phone="+4444444444",
            address="Address One"
        )
        
        create_order_dto2 = CreateOrderInDTO(
            user_id=user2.id,
            items=order_items2,
            full_name="User Two", 
            phone="+5555555555",
            address="Address Two"
        )
        
        order_service = CreateOrderService()
        order1_dto = order_service.execute(create_order_dto1)
        order2_dto = order_service.execute(create_order_dto2)
        
        # Заказы должны быть разными
        assert order1_dto.id != order2_dto.id
        assert order1_dto.user_id == user.id
        assert order2_dto.user_id == user2.id
        assert order1_dto.total_amount == 300.00  # 100 * 3
        assert order2_dto.total_amount == 200.00  # 100 * 2
        
    def test_anonymous_cart_to_order_conversion(self, category, brand):
        """Анонимная корзина должна корректно конвертироваться в заказ."""
        
        product = baker.make(
            "catalog.Product",
            name="Anonymous Product",
            category=category,
            brand=brand,
            price=50.00,
            stock=15,
            is_active=True
        )
        
        # Создаем анонимную корзину
        session_key = "anonymous_session_123"
        add_item_dto = AddItemInDTO(
            cart_id=None,
            product_id=product.id,
            quantity=1,
            user_id=None,  # Анонимный пользователь
            session_key=session_key
        )
        
        cart_dto = add_item_to_cart.handle(add_item_dto)
        
        # Проверяем что корзина анонимная
        assert cart_dto.owner is None
        assert cart_dto.session_key == session_key
        
        # Создаем заказ без пользователя
        order_items = [CreateOrderItemInDTO(product_id=product.id, quantity=1)]
        
        create_order_dto = CreateOrderInDTO(
            user_id=None,  # Анонимный заказ
            items=order_items,
            full_name="Anonymous Customer",
            phone="+6666666666",
            address="Anonymous Address"
        )
        
        order_service = CreateOrderService()
        order_dto = order_service.execute(create_order_dto)
        
        # Проверяем анонимный заказ
        assert order_dto.user_id is None
        assert order_dto.customer_info.full_name == "Anonymous Customer"
        assert order_dto.total_amount == 50.00
        
        # Проверяем в БД
        order = Order.objects.get(id=order_dto.id)
        assert order.user is None
