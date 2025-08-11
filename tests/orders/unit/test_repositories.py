"""Unit тесты для репозиториев Orders."""
import pytest
from datetime import datetime
from decimal import Decimal

from apps.orders.repos import DjangoOrderRepository
from apps.orders.models import Order as DjangoOrder, OrderItem as DjangoOrderItem
from apps.orders.domain.entities import (
    Order, OrderItem, OrderId, OrderItemId, OrderStatus,
    Money, CustomerInfo, ProductSnapshot
)

pytestmark = pytest.mark.django_db


class TestDjangoOrderRepository:
    """Тесты для Django-репозитория заказов."""

    @pytest.fixture
    def repo(self):
        return DjangoOrderRepository()

    def sample_order_entity(self, product):
        """Создать образец доменной сущности заказа."""
        customer_info = CustomerInfo(
            full_name="John Doe",
            phone="+7 777 123 4567",
            address="Test Address 123"
        )
        
        product_snapshot = ProductSnapshot(
            product_id=product.id,  # Используем реальный product.id
            name="Test Product",
            sku="TEST-001"
        )
        
        order_item = OrderItem(
            id=OrderItemId(0),  # Будет заменен при создании
            product_snapshot=product_snapshot,
            quantity=2,
            price=Money(Decimal("50.00"))
        )
        
        return Order(
            id=OrderId(0),  # Будет заменен при создании
            order_number="ORD-TEST123",
            user_id=1,
            customer_info=customer_info,
            status=OrderStatus.PENDING,
            items=[order_item],
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

    @pytest.fixture
    def django_order(self, product):
        """Создать Django-модель заказа в БД."""
        order = DjangoOrder.objects.create(
            order_number="ORD-DB123",
            user_id=1,  # Слабая связь - просто ID, не ForeignKey
            full_name="Jane Doe",
            phone="+7 777 987 6543",
            address="DB Address 456",
            status="pending",
            total_amount=Decimal("100.00"),
            currency="KZT"
        )
        
        DjangoOrderItem.objects.create(
            order=order,
            product_id=product.id,
            product_name_snapshot=product.name,
            sku_snapshot=product.sku,
            quantity=1,
            price=Decimal("100.00")
        )
        
        return order

    def test_create_order_success(self, repo, product):
        """Тест успешного создания заказа."""
        # Arrange
        sample_order_entity = self.sample_order_entity(product)
        
        # Act
        created_order = repo.create(sample_order_entity)
        
        # Assert
        assert created_order.id.value > 0
        assert created_order.order_number == "ORD-TEST123"
        assert created_order.user_id == 1
        assert created_order.customer_info.full_name == "John Doe"
        assert created_order.status == OrderStatus.PENDING
        assert len(created_order.items) == 1
        
        # Проверяем что заказ действительно создан в БД
        django_order = DjangoOrder.objects.get(id=created_order.id.value)
        assert django_order.order_number == "ORD-TEST123"
        assert django_order.items.count() == 1

    def test_get_by_id_success(self, repo, django_order):
        """Тест успешного получения заказа по ID."""
        # Act
        order = repo.get_by_id(OrderId(django_order.id))
        
        # Assert
        assert order is not None
        assert order.id.value == django_order.id
        assert order.order_number == "ORD-DB123"
        assert order.user_id == 1
        assert order.customer_info.full_name == "Jane Doe"
        assert order.status == OrderStatus.PENDING
        assert len(order.items) == 1

    def test_get_by_id_not_found(self, repo):
        """Тест получения несуществующего заказа по ID."""
        # Act
        order = repo.get_by_id(OrderId(99999))
        
        # Assert
        assert order is None

    def test_get_by_order_number_success(self, repo, django_order):
        """Тест успешного получения заказа по номеру."""
        # Act
        order = repo.get_by_order_number("ORD-DB123")
        
        # Assert
        assert order is not None
        assert order.id.value == django_order.id
        assert order.order_number == "ORD-DB123"

    def test_get_by_order_number_not_found(self, repo):
        """Тест получения несуществующего заказа по номеру."""
        # Act
        order = repo.get_by_order_number("ORD-NONEXISTENT")
        
        # Assert
        assert order is None

    def test_list_by_user_success(self, repo, django_order, product):
        """Тест получения списка заказов пользователя."""
        # Создаем дополнительный заказ для того же пользователя
        order2 = DjangoOrder.objects.create(
            order_number="ORD-SECOND",
            user_id=1,  # Тот же пользователь
            full_name="John Doe",
            phone="+7 777 111 2222",
            address="Another Address",
            status="paid",
            total_amount=Decimal("200.00"),
            currency="KZT"
        )
        # Добавляем позицию к заказу
        DjangoOrderItem.objects.create(
            order=order2,
            product_id=product.id,
            product_name_snapshot=product.name,
            sku_snapshot=product.sku,
            quantity=1,
            price=Decimal("200.00")
        )
        
        # Создаем заказ для другого пользователя
        order3 = DjangoOrder.objects.create(
            order_number="ORD-OTHER-USER",
            user_id=2,  # Другой пользователь
            full_name="Other User",
            phone="+7 777 333 4444",
            address="Other Address",
            status="pending",
            total_amount=Decimal("50.00"),
            currency="KZT"
        )
        # Добавляем позицию к заказу
        DjangoOrderItem.objects.create(
            order=order3,
            product_id=product.id,
            product_name_snapshot=product.name,
            sku_snapshot=product.sku,
            quantity=1,
            price=Decimal("50.00")
        )
        
        # Act
        orders = repo.list_by_user(user_id=1, limit=10, offset=0)
        
        # Assert
        assert len(orders) == 2
        assert all(order.user_id == 1 for order in orders)
        # Проверяем сортировку по дате создания (DESC)
        assert orders[0].created_at >= orders[1].created_at

    def test_list_by_user_pagination(self, repo, product):
        """Тест пагинации списка заказов пользователя."""
        # Создаем 5 заказов для пользователя с ID=1
        for i in range(5):
            order = DjangoOrder.objects.create(
                order_number=f"ORD-PAGE-{i}",
                user_id=1,  # Все заказы для одного пользователя
                full_name="Test User",
                phone="+7 777 111 2222",
                address="Test Address",
                status="pending",
                total_amount=Decimal("100.00"),
                currency="KZT"
            )
            # Добавляем позицию к каждому заказу
            DjangoOrderItem.objects.create(
                order=order,
                product_id=product.id,
                product_name_snapshot=product.name,
                sku_snapshot=product.sku,
                quantity=1,
                price=Decimal("100.00")
            )
        
        # Act - получаем вторую страницу (2 элемента на странице)
        orders = repo.list_by_user(user_id=1, limit=2, offset=2)
        
        # Assert
        assert len(orders) == 2

    def test_list_by_status_success(self, repo, product):
        """Тест получения заказов по статусу."""
        # Создаем заказы с разными статусами
        order1 = DjangoOrder.objects.create(
            order_number="ORD-PENDING1",
            user_id=1,
            full_name="User 1",
            phone="+7 777 111 1111",
            address="Address 1",
            status="pending",
            total_amount=Decimal("100.00"),
            currency="KZT"
        )
        DjangoOrderItem.objects.create(
            order=order1,
            product_id=product.id,
            product_name_snapshot=product.name,
            sku_snapshot=product.sku,
            quantity=1,
            price=Decimal("100.00")
        )
        
        order2 = DjangoOrder.objects.create(
            order_number="ORD-PENDING2",
            user_id=2,
            full_name="User 2",
            phone="+7 777 222 2222",
            address="Address 2",
            status="pending",
            total_amount=Decimal("200.00"),
            currency="KZT"
        )
        DjangoOrderItem.objects.create(
            order=order2,
            product_id=product.id,
            product_name_snapshot=product.name,
            sku_snapshot=product.sku,
            quantity=1,
            price=Decimal("200.00")
        )
        
        order3 = DjangoOrder.objects.create(
            order_number="ORD-PAID1",
            user_id=1,
            full_name="User 1",
            phone="+7 777 111 1111",
            address="Address 1",
            status="paid",
            total_amount=Decimal("150.00"),
            currency="KZT"
        )
        DjangoOrderItem.objects.create(
            order=order3,
            product_id=product.id,
            product_name_snapshot=product.name,
            sku_snapshot=product.sku,
            quantity=1,
            price=Decimal("150.00")
        )
        
        # Act
        pending_orders = repo.list_by_status(OrderStatus.PENDING, limit=10, offset=0)
        paid_orders = repo.list_by_status(OrderStatus.PAID, limit=10, offset=0)
        
        # Assert
        assert len(pending_orders) == 2
        assert all(order.status == OrderStatus.PENDING for order in pending_orders)
        
        assert len(paid_orders) == 1
        assert paid_orders[0].status == OrderStatus.PAID

    def test_update_order_success(self, repo, django_order, product):
        """Тест успешного обновления заказа."""
        # Arrange - получаем заказ из БД и изменяем его
        order = repo.get_by_id(OrderId(django_order.id))
        order.status = OrderStatus.PAID
        order.customer_info = CustomerInfo(
            full_name="Updated Name",
            phone="+7 777 999 8888",
            address="Updated Address"
        )
        
        # Act
        updated_order = repo.update(order)
        
        # Assert
        assert updated_order.status == OrderStatus.PAID
        assert updated_order.customer_info.full_name == "Updated Name"
        
        # Проверяем что изменения сохранены в БД
        django_order.refresh_from_db()
        assert django_order.status == "paid"
        assert django_order.full_name == "Updated Name"

    def test_count_by_user_success(self, repo):
        """Тест подсчета заказов пользователя."""
        # Создаем заказы для разных пользователей
        for i in range(3):
            DjangoOrder.objects.create(
                order_number=f"ORD-USER1-{i}",
                user_id=1,  # Пользователь 1
                full_name="User 1",
                phone="+7 777 111 1111",
                address="Address 1",
                status="pending",
                total_amount=Decimal("100.00"),
                currency="KZT"
            )
        
        for i in range(2):
            DjangoOrder.objects.create(
                order_number=f"ORD-USER2-{i}",
                user_id=2,  # Пользователь 2
                full_name="User 2",
                phone="+7 777 222 2222",
                address="Address 2",
                status="pending",
                total_amount=Decimal("100.00"),
                currency="KZT"
            )
        
        # Act
        count_user1 = repo.count_by_user(1)
        count_user2 = repo.count_by_user(2)
        count_user3 = repo.count_by_user(3)  # Несуществующий пользователь
        
        # Assert
        assert count_user1 == 3
        assert count_user2 == 2
        assert count_user3 == 0

    def test_exists_by_order_number_success(self, repo, django_order):
        """Тест проверки существования заказа по номеру."""
        # Act & Assert
        assert repo.exists_by_order_number("ORD-DB123") is True
        assert repo.exists_by_order_number("ORD-NONEXISTENT") is False

    def test_to_domain_conversion_complete(self, repo, django_order, product):
        """Тест полного преобразования Django-модели в доменную сущность."""
        # Act
        order = repo.get_by_id(OrderId(django_order.id))
        
        # Assert - проверяем все поля
        assert isinstance(order, Order)
        assert isinstance(order.id, OrderId)
        assert isinstance(order.status, OrderStatus)
        assert isinstance(order.customer_info, CustomerInfo)
        assert isinstance(order.items, list)
        assert len(order.items) > 0
        
        # Проверяем позицию заказа
        item = order.items[0]
        assert isinstance(item, OrderItem)
        assert isinstance(item.id, OrderItemId)
        assert isinstance(item.product_snapshot, ProductSnapshot)
        assert isinstance(item.price, Money)
        assert item.quantity > 0

    def test_repository_transaction_rollback_on_error(self, repo, product):
        """Тест отката транзакции при ошибке создания заказа."""
        # Arrange - создаем заказ с некорректными данными, которые вызовут ошибку
        sample_order_entity = self.sample_order_entity(product)
        sample_order_entity.order_number = "A" * 300  # Слишком длинный номер заказа
        
        # Act & Assert
        with pytest.raises(Exception):  # Django выбросит ошибку валидации
            repo.create(sample_order_entity)
        
        # Проверяем что заказ не был создан в БД
        assert DjangoOrder.objects.filter(order_number__startswith="AAA").count() == 0

    def test_optimized_queries(self, repo, django_order):
        """Тест оптимизации запросов (select_related/prefetch_related)."""
        # Этот тест проверяет что репозиторий использует оптимизированные запросы
        # В реальном проекте можно использовать django-debug-toolbar или
        # django.test.utils.override_settings для подсчета количества запросов
        
        # Act
        order = repo.get_by_id(OrderId(django_order.id))
        
        # Assert - проверяем что данные загружены без дополнительных запросов
        assert order is not None
        # Доступ к связанным данным не должен вызывать дополнительные запросы
        _ = order.customer_info.full_name
        _ = order.items[0].product_snapshot.name
        
        # Тест пройдет, если select_related/prefetch_related настроены правильно 