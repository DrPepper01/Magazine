"""Unit тесты для сервисов Orders."""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from decimal import Decimal

from apps.orders.services import (
    CreateOrderService, GetOrderService, UpdateOrderStatusService, ListUserOrdersService,
    OrderCreationError, ProductNotAvailableError, OrderNotFoundError, InvalidStatusTransitionError
)
from apps.orders.domain.entities import (
    Order, OrderItem, OrderId, OrderItemId, OrderStatus,
    Money, CustomerInfo, ProductSnapshot
)
from apps.orders.dtos import (
    CreateOrderInDTO, CreateOrderItemInDTO, GetOrderInDTO, UpdateOrderStatusInDTO,
    OrderOutDTO, OrderListOutDTO
)
from apps.catalog.domain.entities import Product, ProductId, CategoryId


class TestCreateOrderService:
    """Тесты для сервиса создания заказа."""

    @pytest.fixture
    def mock_order_repo(self):
        return Mock()

    @pytest.fixture
    def mock_product_repo(self):
        return Mock()

    @pytest.fixture
    def service(self, mock_order_repo, mock_product_repo):
        return CreateOrderService(mock_order_repo, mock_product_repo)

    @pytest.fixture
    def valid_create_dto(self):
        return CreateOrderInDTO(
            user_id=1,
            full_name="John Doe",
            phone="+7 777 123 4567",
            address="Test Address 123",
            items=[
                CreateOrderItemInDTO(product_id=1, quantity=2),
                CreateOrderItemInDTO(product_id=2, quantity=1)
            ]
        )

    @pytest.fixture
    def mock_product(self):
        return Product(
            id=ProductId(1),
            name="Test Product",
            slug="test-product",
            sku="TEST-001",
            barcode="123456789",
            category_id=CategoryId(1),
            brand_id=None,
            description="Test description",
            price=Money(Decimal("50.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[],
            images=[],
        )

    def test_create_order_success(self, service, mock_order_repo, mock_product_repo, valid_create_dto, mock_product):
        """Тест успешного создания заказа."""
        # Arrange
        mock_product_repo.get_by_id.return_value = mock_product
        
        created_order = Mock()
        created_order.id.value = 1
        created_order.order_number = "ORD-12345"
        created_order.user_id = 1
        created_order.customer_info.full_name = "John Doe"
        created_order.customer_info.phone = "+7 777 123 4567"
        created_order.customer_info.address = "Test Address 123"
        created_order.status.value = "pending"
        created_order.items = []
        created_order.total_amount.amount = Decimal("100.00")
        created_order.total_amount.currency = "KZT"
        created_order.items_count = 2
        created_order.created_at = datetime.now()
        created_order.updated_at = datetime.now()
        created_order.paid_at = None
        created_order.delivered_at = None
        
        mock_order_repo.create.return_value = created_order

        # Act
        with patch('uuid.uuid4') as mock_uuid:
            mock_uuid.return_value.hex = 'abcdef123456'
            result = service.execute(valid_create_dto)

        # Assert
        assert isinstance(result, OrderOutDTO)
        mock_product_repo.get_by_id.assert_called()
        mock_order_repo.create.assert_called_once()

    def test_create_order_product_not_found(self, service, mock_product_repo, valid_create_dto):
        """Тест создания заказа с несуществующим товаром."""
        # Arrange
        mock_product_repo.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ProductNotAvailableError, match="Product 1 not found"):
            service.execute(valid_create_dto)

    def test_create_order_product_not_active(self, service, mock_product_repo, valid_create_dto, mock_product):
        """Тест создания заказа с неактивным товаром."""
        # Arrange
        mock_product.is_active = False
        mock_product_repo.get_by_id.return_value = mock_product

        # Act & Assert
        with pytest.raises(ProductNotAvailableError, match="Product Test Product is not active"):
            service.execute(valid_create_dto)

    def test_create_order_insufficient_stock(self, service, mock_product_repo, valid_create_dto, mock_product):
        """Тест создания заказа с недостаточным количеством товара."""
        # Arrange
        mock_product.stock = 1  # Меньше чем запрашиваемые 2
        mock_product_repo.get_by_id.return_value = mock_product

        # Act & Assert
        with pytest.raises(ProductNotAvailableError, match="Insufficient stock"):
            service.execute(valid_create_dto)


class TestGetOrderService:
    """Тесты для сервиса получения заказа."""

    @pytest.fixture
    def mock_order_repo(self):
        return Mock()

    @pytest.fixture
    def service(self, mock_order_repo):
        return GetOrderService(mock_order_repo)

    @pytest.fixture
    def mock_order(self):
        order = Mock()
        order.id.value = 1
        order.order_number = "ORD-12345"
        order.user_id = 1
        order.customer_info.full_name = "John Doe"
        order.customer_info.phone = "+7 777 123 4567"
        order.customer_info.address = "Test Address 123"
        order.status.value = "pending"
        order.items = []
        order.total_amount.amount = Decimal("100.00")
        order.total_amount.currency = "KZT"
        order.items_count = 1
        order.created_at = datetime.now()
        order.updated_at = datetime.now()
        order.paid_at = None
        order.delivered_at = None
        return order

    def test_get_order_by_id_success(self, service, mock_order_repo, mock_order):
        """Тест успешного получения заказа по ID."""
        # Arrange
        dto = GetOrderInDTO(order_id=1)
        mock_order_repo.get_by_id.return_value = mock_order

        # Act
        result = service.execute(dto)

        # Assert
        assert isinstance(result, OrderOutDTO)
        mock_order_repo.get_by_id.assert_called_once_with(OrderId(1))

    def test_get_order_by_order_number_success(self, service, mock_order_repo, mock_order):
        """Тест успешного получения заказа по номеру."""
        # Arrange
        dto = GetOrderInDTO(order_number="ORD-12345")
        mock_order_repo.get_by_order_number.return_value = mock_order

        # Act
        result = service.execute(dto)

        # Assert
        assert isinstance(result, OrderOutDTO)
        mock_order_repo.get_by_order_number.assert_called_once_with("ORD-12345")

    def test_get_order_not_found(self, service, mock_order_repo):
        """Тест получения несуществующего заказа."""
        # Arrange
        dto = GetOrderInDTO(order_id=999)
        mock_order_repo.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(OrderNotFoundError, match="Order not found"):
            service.execute(dto)

    def test_get_order_access_denied(self, service, mock_order_repo, mock_order):
        """Тест запроса заказа другого пользователя."""
        # Arrange
        dto = GetOrderInDTO(order_id=1, user_id=999)  # Другой пользователь
        mock_order.user_id = 1  # Владелец заказа
        mock_order_repo.get_by_id.return_value = mock_order

        # Act & Assert
        with pytest.raises(OrderNotFoundError, match="Order not found"):
            service.execute(dto)


class TestUpdateOrderStatusService:
    """Тесты для сервиса обновления статуса заказа."""

    @pytest.fixture
    def mock_order_repo(self):
        return Mock()

    @pytest.fixture
    def service(self, mock_order_repo):
        return UpdateOrderStatusService(mock_order_repo)

    @pytest.fixture
    def mock_pending_order(self):
        order = Mock()
        order.id.value = 1
        order.status = OrderStatus.PENDING
        order.mark_as_paid = Mock()
        order.mark_as_shipped = Mock()
        order.mark_as_delivered = Mock()
        order.cancel = Mock()
        
        # Добавляем атрибуты для _to_output_dto
        order.order_number = "ORD-12345"
        order.user_id = 1
        
        # Создаем Mock для customer_info
        customer_info = Mock()
        customer_info.full_name = "Test User"
        customer_info.phone = "+7 777 123 4567"
        customer_info.address = "Test Address"
        order.customer_info = customer_info
        
        # Создаем Mock для total_amount
        total_amount = Mock()
        total_amount.amount = Decimal("100.00")
        total_amount.currency = "KZT"
        order.total_amount = total_amount
        
        order.items = []
        order.items_count = 1
        order.created_at = datetime.now()
        order.updated_at = datetime.now()
        order.paid_at = None
        order.delivered_at = None
        return order

    def test_update_status_to_paid_success(self, service, mock_order_repo, mock_pending_order):
        """Тест успешного обновления статуса на PAID."""
        # Arrange
        dto = UpdateOrderStatusInDTO(order_id=1, new_status="paid")
        mock_order_repo.get_by_id.return_value = mock_pending_order
        mock_order_repo.update.return_value = mock_pending_order

        # Act
        result = service.execute(dto)

        # Assert
        mock_pending_order.mark_as_paid.assert_called_once()
        mock_order_repo.update.assert_called_once()

    def test_update_status_to_shipped_success(self, service, mock_order_repo, mock_pending_order):
        """Тест успешного обновления статуса на SHIPPED."""
        # Arrange
        dto = UpdateOrderStatusInDTO(order_id=1, new_status="shipped")
        mock_order_repo.get_by_id.return_value = mock_pending_order
        mock_order_repo.update.return_value = mock_pending_order

        # Act
        result = service.execute(dto)

        # Assert
        mock_pending_order.mark_as_shipped.assert_called_once()
        mock_order_repo.update.assert_called_once()

    def test_update_status_to_delivered_success(self, service, mock_order_repo, mock_pending_order):
        """Тест успешного обновления статуса на DELIVERED."""
        # Arrange
        dto = UpdateOrderStatusInDTO(order_id=1, new_status="delivered")
        mock_order_repo.get_by_id.return_value = mock_pending_order
        mock_order_repo.update.return_value = mock_pending_order

        # Act
        result = service.execute(dto)

        # Assert
        mock_pending_order.mark_as_delivered.assert_called_once()
        mock_order_repo.update.assert_called_once()

    def test_update_status_to_cancelled_success(self, service, mock_order_repo, mock_pending_order):
        """Тест успешного обновления статуса на CANCELLED."""
        # Arrange
        dto = UpdateOrderStatusInDTO(order_id=1, new_status="cancelled")
        mock_order_repo.get_by_id.return_value = mock_pending_order
        mock_order_repo.update.return_value = mock_pending_order

        # Act
        result = service.execute(dto)

        # Assert
        mock_pending_order.cancel.assert_called_once()
        mock_order_repo.update.assert_called_once()

    def test_update_status_order_not_found(self, service, mock_order_repo):
        """Тест обновления статуса несуществующего заказа."""
        # Arrange
        from apps.orders.services.update_order_status import OrderNotFoundError
        dto = UpdateOrderStatusInDTO(order_id=999, new_status="paid")
        mock_order_repo.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(OrderNotFoundError, match="Order 999 not found"):
            service.execute(dto)

    def test_update_status_invalid_status(self, service, mock_order_repo, mock_pending_order):
        """Тест обновления на невалидный статус."""
        # Arrange
        dto = UpdateOrderStatusInDTO(order_id=1, new_status="invalid_status")
        mock_order_repo.get_by_id.return_value = mock_pending_order

        # Act & Assert
        with pytest.raises(InvalidStatusTransitionError, match="Invalid status: invalid_status"):
            service.execute(dto)

    def test_update_status_unsupported_transition(self, service, mock_order_repo, mock_pending_order):
        """Тест неподдерживаемого перехода статуса."""
        # Arrange
        dto = UpdateOrderStatusInDTO(order_id=1, new_status="pending")  # Переход на PENDING не поддерживается
        mock_order_repo.get_by_id.return_value = mock_pending_order

        # Act & Assert
        with pytest.raises(InvalidStatusTransitionError, match="Transition to pending is not supported"):
            service.execute(dto)


class TestListUserOrdersService:
    """Тесты для сервиса получения списка заказов пользователя."""

    @pytest.fixture
    def mock_order_repo(self):
        return Mock()

    @pytest.fixture
    def service(self, mock_order_repo):
        return ListUserOrdersService(mock_order_repo)

    @pytest.fixture
    def mock_orders(self):
        orders = []
        for i in range(3):
            order = Mock()
            order.id.value = i + 1
            order.order_number = f"ORD-{i+1:05d}"
            order.status.value = "pending"
            order.total_amount.amount = Decimal("100.00")
            order.total_amount.currency = "KZT"
            order.items_count = 1
            order.created_at = datetime.now()
            orders.append(order)
        return orders

    def test_list_user_orders_success(self, service, mock_order_repo, mock_orders):
        """Тест успешного получения списка заказов."""
        # Arrange
        user_id = 1
        mock_order_repo.list_by_user.return_value = mock_orders
        mock_order_repo.count_by_user.return_value = 3

        # Act
        result = service.execute(user_id, page=1, per_page=20)

        # Assert
        assert isinstance(result, OrderListOutDTO)
        assert len(result.orders) == 3
        assert result.total_count == 3
        assert result.page == 1
        assert result.per_page == 20
        assert result.total_pages == 1

        mock_order_repo.list_by_user.assert_called_once_with(user_id, limit=20, offset=0)
        mock_order_repo.count_by_user.assert_called_once_with(user_id)

    def test_list_user_orders_pagination(self, service, mock_order_repo):
        """Тест пагинации списка заказов."""
        # Arrange
        user_id = 1
        mock_order_repo.list_by_user.return_value = []
        mock_order_repo.count_by_user.return_value = 45

        # Act
        result = service.execute(user_id, page=2, per_page=20)

        # Assert
        assert result.page == 2
        assert result.per_page == 20
        assert result.total_pages == 3  # ceil(45/20)

        mock_order_repo.list_by_user.assert_called_once_with(user_id, limit=20, offset=20)

    def test_list_user_orders_invalid_page(self, service, mock_order_repo):
        """Тест обработки невалидного номера страницы."""
        # Arrange
        user_id = 1
        mock_order_repo.list_by_user.return_value = []
        mock_order_repo.count_by_user.return_value = 0

        # Act
        result = service.execute(user_id, page=0, per_page=20)  # Невалидная страница

        # Assert
        assert result.page == 1  # Должна быть исправлена на 1

    def test_list_user_orders_invalid_per_page(self, service, mock_order_repo):
        """Тест обработки невалидного количества на странице."""
        # Arrange
        user_id = 1
        mock_order_repo.list_by_user.return_value = []
        mock_order_repo.count_by_user.return_value = 0

        # Act
        result = service.execute(user_id, page=1, per_page=0)  # Невалидное количество

        # Assert
        assert result.per_page == 20  # Должно быть исправлено на значение по умолчанию

    def test_list_user_orders_large_per_page(self, service, mock_order_repo):
        """Тест ограничения максимального количества на странице."""
        # Arrange
        user_id = 1
        mock_order_repo.list_by_user.return_value = []
        mock_order_repo.count_by_user.return_value = 0

        # Act
        result = service.execute(user_id, page=1, per_page=150)  # Слишком большое количество

        # Assert
        assert result.per_page == 20  # Должно быть ограничено 