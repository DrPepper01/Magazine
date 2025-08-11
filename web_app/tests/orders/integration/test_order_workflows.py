"""Integration тесты для комплексных workflow заказов."""
import pytest
from decimal import Decimal
from django.utils import timezone

from apps.orders.services import (
    CreateOrderService, GetOrderService, UpdateOrderStatusService, ListUserOrdersService
)
from apps.orders.repos import DjangoOrderRepository
from apps.catalog.repos import DjangoProductRepository
from apps.orders.dtos import (
    CreateOrderInDTO, CreateOrderItemInDTO, GetOrderInDTO, UpdateOrderStatusInDTO
)
from apps.orders.domain.entities import OrderStatus

pytestmark = pytest.mark.django_db


class TestOrderWorkflows:
    """Integration тесты для полных workflow заказов."""

    @pytest.fixture
    def order_repo(self):
        return DjangoOrderRepository()

    @pytest.fixture
    def product_repo(self):
        return DjangoProductRepository()

    @pytest.fixture
    def create_service(self, order_repo, product_repo):
        return CreateOrderService(order_repo, product_repo)

    @pytest.fixture
    def get_service(self, order_repo):
        return GetOrderService(order_repo)

    @pytest.fixture
    def update_status_service(self, order_repo):
        return UpdateOrderStatusService(order_repo)

    @pytest.fixture
    def list_service(self, order_repo):
        return ListUserOrdersService(order_repo)

    def test_complete_order_lifecycle(self, create_service, get_service, update_status_service, product):
        """Тест полного жизненного цикла заказа от создания до доставки."""
        # 1. Создаем заказ
        create_dto = CreateOrderInDTO(
            user_id=1,  # Слабая связь - просто ID пользователя
            full_name="John Doe",
            phone="+7 777 123 4567",
            address="Test Address 123",
            items=[
                CreateOrderItemInDTO(product_id=product.id, quantity=2)
            ]
        )
        
        created_order = create_service.execute(create_dto)
        assert created_order.status == "pending"
        assert created_order.items_count == 2
        
        # 2. Получаем созданный заказ
        get_dto = GetOrderInDTO(order_id=created_order.id)
        retrieved_order = get_service.execute(get_dto)
        assert retrieved_order.id == created_order.id
        assert retrieved_order.order_number == created_order.order_number
        
        # 3. Отмечаем заказ как оплаченный
        update_dto = UpdateOrderStatusInDTO(order_id=created_order.id, new_status="paid")
        paid_order = update_status_service.execute(update_dto)
        assert paid_order.status == "paid"
        assert paid_order.paid_at is not None
        
        # 4. Отмечаем заказ как отгруженный
        update_dto = UpdateOrderStatusInDTO(order_id=created_order.id, new_status="shipped")
        shipped_order = update_status_service.execute(update_dto)
        assert shipped_order.status == "shipped"
        
        # 5. Отмечаем заказ как доставленный
        update_dto = UpdateOrderStatusInDTO(order_id=created_order.id, new_status="delivered")
        delivered_order = update_status_service.execute(update_dto)
        assert delivered_order.status == "delivered"
        assert delivered_order.delivered_at is not None

    def test_order_cancellation_workflow(self, create_service, update_status_service, product):
        """Тест workflow отмены заказа."""
        # 1. Создаем заказ
        create_dto = CreateOrderInDTO(
            user_id=1,
            full_name="Jane Doe",
            phone="+7 777 987 6543",
            address="Cancel Address 456",
            items=[
                CreateOrderItemInDTO(product_id=product.id, quantity=1)
            ]
        )
        
        order = create_service.execute(create_dto)
        
        # 2. Отменяем заказ в статусе PENDING
        update_dto = UpdateOrderStatusInDTO(order_id=order.id, new_status="cancelled")
        cancelled_order = update_status_service.execute(update_dto)
        assert cancelled_order.status == "cancelled"

    def test_multi_item_order_creation(self, create_service, category):
        """Тест создания заказа с несколькими позициями."""
        # Создаем дополнительные товары
        from apps.catalog.models import Product
        
        product1 = Product.objects.create(
            name="Product 1",
            slug="product-1",
            sku="PROD-001",
            category=category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        
        product2 = Product.objects.create(
            name="Product 2",
            slug="product-2",
            sku="PROD-002",
            category=category,
            price=Decimal("50.00"),
            stock=5,
            is_active=True
        )
        
        # Создаем заказ с несколькими позициями
        create_dto = CreateOrderInDTO(
            user_id=1,
            full_name="Multi Item User",
            phone="+7 777 555 1234",
            address="Multi Item Address",
            items=[
                CreateOrderItemInDTO(product_id=product1.id, quantity=2),
                CreateOrderItemInDTO(product_id=product2.id, quantity=3)
            ]
        )
        
        order = create_service.execute(create_dto)
        
        # Проверяем что все позиции созданы корректно
        assert len(order.items) == 2
        assert order.items_count == 5  # 2 + 3
        
        # Проверяем расчет общей суммы
        expected_total = Decimal("100.00") * 2 + Decimal("50.00") * 3  # 200 + 150 = 350
        assert order.total_amount == expected_total

    def test_user_orders_listing(self, create_service, list_service, product):
        """Тест получения списка заказов пользователя."""
        user_id = 1
        
        # Создаем несколько заказов для пользователя
        for i in range(3):
            create_dto = CreateOrderInDTO(
                user_id=user_id,
                full_name=f"User {i}",
                phone=f"+7 777 {i:03d} 1111",
                address=f"Address {i}",
                items=[
                    CreateOrderItemInDTO(product_id=product.id, quantity=1)
                ]
            )
            create_service.execute(create_dto)
        
        # Создаем заказ для другого пользователя
        create_dto = CreateOrderInDTO(
            user_id=2,  # Другой пользователь для проверки изоляции
            full_name="Other User",
            phone="+7 777 999 9999",
            address="Other Address",
            items=[
                CreateOrderItemInDTO(product_id=product.id, quantity=1)
            ]
        )
        create_service.execute(create_dto)
        
        # Получаем список заказов первого пользователя
        orders_list = list_service.execute(user_id=user_id, page=1, per_page=10)
        
        assert orders_list.total_count == 3
        assert len(orders_list.orders) == 3
        assert all(order.id > 0 for order in orders_list.orders)
        
        # Проверяем пагинацию
        paginated_list = list_service.execute(user_id=user_id, page=1, per_page=2)
        assert len(paginated_list.orders) == 2
        assert paginated_list.total_pages == 2

    def test_order_access_control(self, create_service, get_service, product):
        """Тест контроля доступа к заказам."""
        # Создаем заказ для пользователя 1
        create_dto = CreateOrderInDTO(
            user_id=1,  # Пользователь 1
            full_name="User 1",
            phone="+7 777 111 1111",
            address="User 1 Address",
            items=[
                CreateOrderItemInDTO(product_id=product.id, quantity=1)
            ]
        )
        
        order = create_service.execute(create_dto)
        
        # Пользователь 1 может получить свой заказ
        get_dto = GetOrderInDTO(order_id=order.id, user_id=1)
        retrieved_order = get_service.execute(get_dto)
        assert retrieved_order.id == order.id
        
        # Пользователь 2 не может получить чужой заказ (контроль доступа)
        from apps.orders.services import OrderNotFoundError
        get_dto = GetOrderInDTO(order_id=order.id, user_id=2)  # Другой пользователь
        with pytest.raises(OrderNotFoundError):
            get_service.execute(get_dto)

    def test_order_snapshot_immutability(self, create_service, get_service, product):
        """Тест неизменности снимка товара в заказе при изменении товара в каталоге."""
                # Создаем заказ
        original_product_name = product.name
        original_product_sku = product.sku
        original_price = Decimal(str(product.price))  # Конвертируем в Decimal

        create_dto = CreateOrderInDTO(
            user_id=1,
            full_name="Snapshot User",
            phone="+7 777 123 0000",
            address="Snapshot Address",
            items=[
                CreateOrderItemInDTO(product_id=product.id, quantity=1)
            ]
        )
        
        order = create_service.execute(create_dto)
        
        # Изменяем товар в каталоге
        product.name = "Changed Product Name"
        product.sku = "CHANGED-SKU"
        product.price = Decimal("999.99")
        product.save()
        
        # Получаем заказ и проверяем что снимок не изменился
        get_dto = GetOrderInDTO(order_id=order.id)
        retrieved_order = get_service.execute(get_dto)
        
        item = retrieved_order.items[0]
        assert item.product_snapshot.name == original_product_name
        assert item.product_snapshot.sku == original_product_sku
        assert item.price == original_price

    def test_order_business_rules_validation(self, create_service, update_status_service, product):
        """Тест валидации бизнес-правил при смене статусов."""
        # Создаем заказ
        create_dto = CreateOrderInDTO(
            user_id=1,
            full_name="Business Rules User",
            phone="+7 777 000 1111",
            address="Business Address",
            items=[
                CreateOrderItemInDTO(product_id=product.id, quantity=1)
            ]
        )
        
        order = create_service.execute(create_dto)
        
        # Пытаемся перевести заказ сразу в SHIPPED (минуя PAID)
        from apps.orders.services import InvalidStatusTransitionError
        
        update_dto = UpdateOrderStatusInDTO(order_id=order.id, new_status="shipped")
        with pytest.raises(ValueError):  # Доменная логика должна предотвратить некорректный переход
            update_status_service.execute(update_dto)
        
        # Правильная последовательность: PENDING -> PAID -> SHIPPED
        update_dto = UpdateOrderStatusInDTO(order_id=order.id, new_status="paid")
        paid_order = update_status_service.execute(update_dto)
        assert paid_order.status == "paid"
        
        update_dto = UpdateOrderStatusInDTO(order_id=order.id, new_status="shipped")
        shipped_order = update_status_service.execute(update_dto)
        assert shipped_order.status == "shipped"

    def test_concurrent_order_operations(self, create_service, update_status_service, product):
        """Тест корректности работы при конкурентных операциях."""
        # Этот тест имитирует ситуацию когда несколько процессов
        # одновременно пытаются изменить один заказ
        
        # Создаем заказ
        create_dto = CreateOrderInDTO(
            user_id=1,
            full_name="Concurrent User",
            phone="+7 777 concurrent",
            address="Concurrent Address",
            items=[
                CreateOrderItemInDTO(product_id=product.id, quantity=1)
            ]
        )
        
        order = create_service.execute(create_dto)
        
        # В реальном проекте здесь можно использовать threading
        # или асинхронные операции для проверки конкурентности
        # Пока проверяем базовую функциональность
        
        update_dto = UpdateOrderStatusInDTO(order_id=order.id, new_status="paid")
        updated_order = update_status_service.execute(update_dto)
        assert updated_order.status == "paid" 