"""Unit-тесты для бизнес-логики заказов."""
import pytest
from unittest.mock import Mock, patch
from decimal import Decimal
from model_bakery import baker

from apps.orders.services.create_order import (
    CreateOrderService, 
    OrderCreationError, 
    ProductNotAvailableError
)
from apps.orders.dtos import CreateOrderInDTO, CreateOrderItemInDTO
from apps.catalog.domain.entities import Product, ProductId, Money


@pytest.mark.django_db
class TestCreateOrderBusinessLogic:
    """Тесты бизнес-логики создания заказа."""
    
    def test_create_order_with_insufficient_stock(self, user, category, brand):
        """Попытка создать заказ с товаром, у которого stock меньше quantity."""
        # Создаем товар с ограниченным остатком
        product = baker.make(
            "catalog.Product",
            name="Limited Stock Product",
            category=category,
            brand=brand,
            price=100.00,
            stock=2,  # Остаток = 2
            is_active=True
        )
        
        # Пытаемся заказать больше, чем есть в наличии
        item_dto = CreateOrderItemInDTO(
            product_id=product.id,
            quantity=5  # Больше чем stock=2
        )
        
        dto = CreateOrderInDTO(
            user_id=user.id,
            items=[item_dto],
            full_name="John Doe",
            phone="+1234567890",
            address="123 Main St"
        )
        
        service = CreateOrderService()
        
        # Должно выбросить ProductNotAvailableError
        with pytest.raises(ProductNotAvailableError) as exc_info:
            service.execute(dto)
            
        error_message = str(exc_info.value)
        assert "Insufficient stock" in error_message
        assert "Available: 2" in error_message
        assert "requested: 5" in error_message
        
    def test_create_order_with_inactive_product(self, user, category, brand):
        """Попытка создать заказ с неактивным товаром."""
        # Создаем неактивный товар
        product = baker.make(
            "catalog.Product",
            name="Inactive Product",
            category=category,
            brand=brand,
            price=50.00,
            stock=10,
            is_active=False  # Товар деактивирован
        )
        
        item_dto = CreateOrderItemInDTO(
            product_id=product.id,
            quantity=1
        )
        
        dto = CreateOrderInDTO(
            user_id=user.id,
            items=[item_dto],
            full_name="Jane Smith",
            phone="+1234567891",
            address="456 Oak Ave"
        )
        
        service = CreateOrderService()
        
        # Должно выбросить ProductNotAvailableError
        with pytest.raises(ProductNotAvailableError) as exc_info:
            service.execute(dto)
            
        error_message = str(exc_info.value)
        assert "is not active" in error_message
        assert product.name in error_message
        
    def test_create_order_with_nonexistent_product(self, user):
        """Попытка создать заказ с несуществующим товаром."""
        item_dto = CreateOrderItemInDTO(
            product_id=99999,  # Несуществующий ID
            quantity=1
        )
        
        dto = CreateOrderInDTO(
            user_id=user.id,
            items=[item_dto],
            full_name="Bob Johnson",
            phone="+1234567892",
            address="789 Pine St"
        )
        
        service = CreateOrderService()
        
        # Должно выбросить ProductNotAvailableError
        with pytest.raises(ProductNotAvailableError) as exc_info:
            service.execute(dto)
            
        error_message = str(exc_info.value)
        assert "not found" in error_message
        assert "99999" in error_message
        
    def test_create_order_successful_with_valid_data(self, user, category, brand):
        """Успешное создание заказа с валидными данными."""
        # Создаем товары с достаточным остатком
        product1 = baker.make(
            "catalog.Product",
            name="Product 1",
            category=category,
            brand=brand,
            price=100.00,
            stock=10,
            is_active=True,
            sku="SKU001"
        )
        
        product2 = baker.make(
            "catalog.Product",
            name="Product 2", 
            category=category,
            brand=brand,
            price=200.00,
            stock=5,
            is_active=True,
            sku="SKU002"
        )
        
        # Создаем позиции заказа
        items = [
            CreateOrderItemInDTO(product_id=product1.id, quantity=2),
            CreateOrderItemInDTO(product_id=product2.id, quantity=1)
        ]
        
        dto = CreateOrderInDTO(
            user_id=user.id,
            items=items,
            full_name="Alice Cooper",
            phone="+1234567893",
            address="321 Elm St"
        )
        
        service = CreateOrderService()
        
        # Должно быть успешно
        result = service.execute(dto)
        
        # Проверяем результат
        assert result.user_id == user.id
        assert result.customer_info.full_name == "Alice Cooper"
        assert result.customer_info.phone == "+1234567893"
        assert result.customer_info.address == "321 Elm St"
        
        # Проверяем позиции
        assert len(result.items) == 2
        
        # Проверяем общую сумму: (100*2) + (200*1) = 400
        assert result.total_amount == 400.00
        assert result.items_count == 3  # 2 + 1
        
        # Проверяем что номер заказа сгенерирован
        assert result.order_number.startswith("ORD-")
        assert len(result.order_number) == 16  # ORD- + 12 символов hex
        
    def test_create_order_preserves_product_snapshots(self, user, category, brand):
        """Заказ должен сохранять снимки товаров на момент создания."""
        # Создаем товар
        product = baker.make(
            "catalog.Product",
            name="Original Name",
            category=category,
            brand=brand,
            price=150.00,
            stock=5,
            is_active=True,
            sku="ORIGINAL-SKU"
        )
        
        item_dto = CreateOrderItemInDTO(
            product_id=product.id,
            quantity=1
        )
        
        dto = CreateOrderInDTO(
            user_id=user.id,
            items=[item_dto],
            full_name="Test User",
            phone="+1234567894",
            address="Test Address"
        )
        
        service = CreateOrderService()
        result = service.execute(dto)
        
        # Проверяем снимок товара в заказе
        order_item = result.items[0]
        
        assert order_item.product_snapshot.product_id == product.id
        assert order_item.product_snapshot.name == "Original Name"
        assert order_item.product_snapshot.sku == "ORIGINAL-SKU"
        assert order_item.price == 150.00
        
    def test_create_order_calculates_totals_correctly(self, user, category, brand):
        """Заказ должен правильно рассчитывать общие суммы."""
        # Создаем товары с разными ценами
        expensive_product = baker.make(
            "catalog.Product",
            name="Expensive Item",
            category=category,
            brand=brand,
            price=999.99,
            stock=3,
            is_active=True
        )
        
        cheap_product = baker.make(
            "catalog.Product",
            name="Cheap Item",
            category=category,
            brand=brand,
            price=1.50,
            stock=100,
            is_active=True
        )
        
        items = [
            CreateOrderItemInDTO(product_id=expensive_product.id, quantity=2),  # 999.99 * 2 = 1999.98
            CreateOrderItemInDTO(product_id=cheap_product.id, quantity=10)      # 1.50 * 10 = 15.00
        ]
        
        dto = CreateOrderInDTO(
            user_id=user.id,
            items=items,
            full_name="Math Tester",
            phone="+1234567895",
            address="Calculator St"
        )
        
        service = CreateOrderService()
        result = service.execute(dto)
        
        # Проверяем расчеты
        expected_total = (999.99 * 2) + (1.50 * 10)  # 1999.98 + 15.00 = 2014.98
        assert result.total_amount == expected_total
        assert result.items_count == 12  # 2 + 10
        
        # Проверяем суммы по позициям
        expensive_item = next(item for item in result.items if item.quantity == 2)
        cheap_item = next(item for item in result.items if item.quantity == 10)
        
        assert expensive_item.total_price == 1999.98
        assert cheap_item.total_price == 15.00
        
    def test_create_order_generates_unique_order_numbers(self, user, category, brand):
        """Каждый заказ должен получать уникальный номер."""
        # Создаем товар
        product = baker.make(
            "catalog.Product",
            name="Test Product",
            category=category,
            brand=brand,
            price=50.00,
            stock=100,
            is_active=True
        )
        
        item_dto = CreateOrderItemInDTO(
            product_id=product.id,
            quantity=1
        )
        
        # Создаем несколько заказов
        service = CreateOrderService()
        order_numbers = set()
        
        for i in range(5):
            dto = CreateOrderInDTO(
                user_id=user.id,
                items=[item_dto],
                full_name=f"User {i}",
                phone=f"+123456789{i}",
                address=f"Address {i}"
            )
            
            result = service.execute(dto)
            order_numbers.add(result.order_number)
        
        # Все номера должны быть уникальными
        assert len(order_numbers) == 5
        
        # Все номера должны иметь правильный формат
        for order_number in order_numbers:
            assert order_number.startswith("ORD-")
            assert len(order_number) == 16
            
    def test_create_order_with_multiple_items_same_product(self, user, category, brand):
        """Тест создания заказа с несколькими позициями одного товара."""
        product = baker.make(
            "catalog.Product",
            name="Bulk Product",
            category=category,
            brand=brand,
            price=25.00,
            stock=50,
            is_active=True
        )
        
        # Создаем несколько позиций одного товара (может быть разные размеры/цвета)
        items = [
            CreateOrderItemInDTO(product_id=product.id, quantity=3),
            CreateOrderItemInDTO(product_id=product.id, quantity=2),
            CreateOrderItemInDTO(product_id=product.id, quantity=1)
        ]
        
        dto = CreateOrderInDTO(
            user_id=user.id,
            items=items,
            full_name="Bulk Buyer",
            phone="+1234567896",
            address="Warehouse St"
        )
        
        service = CreateOrderService()
        result = service.execute(dto)
        
        # Должно быть 3 отдельные позиции
        assert len(result.items) == 3
        
        # Общее количество: 3 + 2 + 1 = 6
        assert result.items_count == 6
        
        # Общая сумма: (25.00 * 3) + (25.00 * 2) + (25.00 * 1) = 150.00
        assert result.total_amount == 150.00
        
        # Все позиции должны ссылаться на один товар
        for item in result.items:
            assert item.product_snapshot.product_id == product.id
            
    def test_create_order_validates_stock_across_multiple_items(self, user, category, brand):
        """Валидация остатков должна учитывать все позиции одного товара."""
        product = baker.make(
            "catalog.Product",
            name="Limited Product",
            category=category,
            brand=brand,
            price=75.00,
            stock=5,  # Всего 5 штук
            is_active=True
        )
        
        # Пытаемся заказать в сумме больше остатка
        items = [
            CreateOrderItemInDTO(product_id=product.id, quantity=3),  # 3 штуки
            CreateOrderItemInDTO(product_id=product.id, quantity=3)   # Еще 3 штуки, итого 6 > 5
        ]
        
        dto = CreateOrderInDTO(
            user_id=user.id,
            items=items,
            full_name="Greedy Buyer",
            phone="+1234567897",
            address="Greed St"
        )
        
        service = CreateOrderService()
        
        # Должно выбросить ошибку на втором товаре
        # (первый пройдет валидацию, второй нет)
        with pytest.raises(ProductNotAvailableError) as exc_info:
            service.execute(dto)
            
        error_message = str(exc_info.value)
        assert "Insufficient stock" in error_message
