"""Unit тесты для доменных сущностей Orders."""
import pytest
from datetime import datetime
from decimal import Decimal

from apps.orders.domain.entities import (
    Order, OrderItem, OrderId, OrderItemId, OrderStatus,
    Money, CustomerInfo, ProductSnapshot
)


class TestMoney:
    """Тесты для Value Object Money."""

    def test_money_creation_valid(self):
        """Тест создания валидного объекта Money."""
        money = Money(Decimal("100.50"), "USD")
        assert money.amount == Decimal("100.50")
        assert money.currency == "USD"

    def test_money_creation_default_currency(self):
        """Тест создания Money с валютой по умолчанию."""
        money = Money(Decimal("50.00"))
        assert money.amount == Decimal("50.00")
        assert money.currency == "KZT"

    def test_money_negative_amount_raises_error(self):
        """Тест что отрицательная сумма вызывает ошибку."""
        with pytest.raises(ValueError, match="Amount cannot be negative"):
            Money(Decimal("-10.00"))

    def test_money_zero_amount_valid(self):
        """Тест что нулевая сумма валидна."""
        money = Money(Decimal("0.00"))
        assert money.amount == Decimal("0.00")


class TestOrderItem:
    """Тесты для сущности OrderItem."""

    @pytest.fixture
    def product_snapshot(self):
        return ProductSnapshot(
            product_id=1,
            name="Test Product",
            sku="TEST-001"
        )

    @pytest.fixture
    def valid_order_item(self, product_snapshot):
        return OrderItem(
            id=OrderItemId(1),
            product_snapshot=product_snapshot,
            quantity=2,
            price=Money(Decimal("50.00"))
        )

    def test_order_item_creation_valid(self, valid_order_item):
        """Тест создания валидной позиции заказа."""
        assert valid_order_item.id.value == 1
        assert valid_order_item.quantity == 2
        assert valid_order_item.price.amount == Decimal("50.00")

    def test_order_item_total_price_calculation(self, valid_order_item):
        """Тест расчета общей стоимости позиции."""
        total = valid_order_item.total_price
        assert total.amount == Decimal("100.00")  # 2 * 50.00
        assert total.currency == "KZT"

    def test_order_item_zero_quantity_raises_error(self, product_snapshot):
        """Тест что нулевое количество вызывает ошибку."""
        with pytest.raises(ValueError, match="Quantity must be positive"):
            OrderItem(
                id=OrderItemId(1),
                product_snapshot=product_snapshot,
                quantity=0,
                price=Money(Decimal("50.00"))
            )

    def test_order_item_negative_quantity_raises_error(self, product_snapshot):
        """Тест что отрицательное количество вызывает ошибку."""
        with pytest.raises(ValueError, match="Quantity must be positive"):
            OrderItem(
                id=OrderItemId(1),
                product_snapshot=product_snapshot,
                quantity=-1,
                price=Money(Decimal("50.00"))
            )

    def test_order_item_negative_price_raises_error(self, product_snapshot):
        """Тест что отрицательная цена вызывает ошибку."""
        with pytest.raises(ValueError, match="Amount cannot be negative"):
            OrderItem(
                id=OrderItemId(1),
                product_snapshot=product_snapshot,
                quantity=1,
                price=Money(Decimal("-10.00"))
            )


class TestOrder:
    """Тесты для агрегата Order."""

    @pytest.fixture
    def customer_info(self):
        return CustomerInfo(
            full_name="John Doe",
            phone="+7 777 123 4567",
            address="Test Address 123"
        )

    @pytest.fixture
    def order_items(self):
        product_snapshot1 = ProductSnapshot(1, "Product 1", "SKU-001")
        product_snapshot2 = ProductSnapshot(2, "Product 2", "SKU-002")
        
        return [
            OrderItem(
                id=OrderItemId(1),
                product_snapshot=product_snapshot1,
                quantity=2,
                price=Money(Decimal("50.00"))
            ),
            OrderItem(
                id=OrderItemId(2),
                product_snapshot=product_snapshot2,
                quantity=1,
                price=Money(Decimal("30.00"))
            )
        ]

    @pytest.fixture
    def valid_order(self, customer_info, order_items):
        return Order(
            id=OrderId(1),
            order_number="ORD-12345",
            user_id=1,
            customer_info=customer_info,
            status=OrderStatus.PENDING,
            items=order_items,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

    def test_order_creation_valid(self, valid_order):
        """Тест создания валидного заказа."""
        assert valid_order.id.value == 1
        assert valid_order.order_number == "ORD-12345"
        assert valid_order.status == OrderStatus.PENDING
        assert len(valid_order.items) == 2

    def test_order_total_amount_calculation(self, valid_order):
        """Тест расчета общей суммы заказа."""
        total = valid_order.total_amount
        assert total.amount == Decimal("130.00")  # 2*50 + 1*30
        assert total.currency == "KZT"

    def test_order_items_count_calculation(self, valid_order):
        """Тест подсчета общего количества товаров."""
        assert valid_order.items_count == 3  # 2 + 1

    def test_order_empty_items_raises_error(self, customer_info):
        """Тест что заказ без позиций вызывает ошибку."""
        with pytest.raises(ValueError, match="Order must have at least one item"):
            Order(
                id=OrderId(1),
                order_number="ORD-12345",
                user_id=1,
                customer_info=customer_info,
                status=OrderStatus.PENDING,
                items=[],
                created_at=datetime.now(),
                updated_at=datetime.now()
            )

    def test_order_empty_order_number_raises_error(self, customer_info, order_items):
        """Тест что пустой номер заказа вызывает ошибку."""
        with pytest.raises(ValueError, match="Order number cannot be empty"):
            Order(
                id=OrderId(1),
                order_number="",
                user_id=1,
                customer_info=customer_info,
                status=OrderStatus.PENDING,
                items=order_items,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )

    def test_order_can_be_cancelled_pending(self, valid_order):
        """Тест что заказ в статусе PENDING может быть отменен."""
        assert valid_order.can_be_cancelled() is True

    def test_order_can_be_cancelled_paid(self, valid_order):
        """Тест что заказ в статусе PAID может быть отменен."""
        valid_order.status = OrderStatus.PAID
        assert valid_order.can_be_cancelled() is True

    def test_order_cannot_be_cancelled_shipped(self, valid_order):
        """Тест что заказ в статусе SHIPPED не может быть отменен."""
        valid_order.status = OrderStatus.SHIPPED
        assert valid_order.can_be_cancelled() is False

    def test_order_can_be_delivered_shipped(self, valid_order):
        """Тест что заказ в статусе SHIPPED может быть доставлен."""
        valid_order.status = OrderStatus.SHIPPED
        assert valid_order.can_be_delivered() is True

    def test_order_cannot_be_delivered_pending(self, valid_order):
        """Тест что заказ в статусе PENDING не может быть доставлен."""
        assert valid_order.can_be_delivered() is False

    def test_order_mark_as_paid_success(self, valid_order):
        """Тест успешной отметки заказа как оплаченного."""
        paid_at = datetime.now()
        valid_order.mark_as_paid(paid_at)
        
        assert valid_order.status == OrderStatus.PAID
        assert valid_order.paid_at == paid_at

    def test_order_mark_as_paid_invalid_status_raises_error(self, valid_order):
        """Тест что нельзя отметить как оплаченный заказ не в статусе PENDING."""
        valid_order.status = OrderStatus.SHIPPED
        
        with pytest.raises(ValueError, match="Cannot mark order as paid from status shipped"):
            valid_order.mark_as_paid(datetime.now())

    def test_order_mark_as_shipped_success(self, valid_order):
        """Тест успешной отметки заказа как отгруженного."""
        valid_order.status = OrderStatus.PAID
        valid_order.mark_as_shipped()
        
        assert valid_order.status == OrderStatus.SHIPPED

    def test_order_mark_as_shipped_invalid_status_raises_error(self, valid_order):
        """Тест что нельзя отметить как отгруженный заказ не в статусе PAID."""
        with pytest.raises(ValueError, match="Cannot mark order as shipped from status pending"):
            valid_order.mark_as_shipped()

    def test_order_mark_as_delivered_success(self, valid_order):
        """Тест успешной отметки заказа как доставленного."""
        valid_order.status = OrderStatus.SHIPPED
        delivered_at = datetime.now()
        valid_order.mark_as_delivered(delivered_at)
        
        assert valid_order.status == OrderStatus.DELIVERED
        assert valid_order.delivered_at == delivered_at

    def test_order_mark_as_delivered_invalid_status_raises_error(self, valid_order):
        """Тест что нельзя отметить как доставленный заказ не в статусе SHIPPED."""
        with pytest.raises(ValueError, match="Cannot mark order as delivered from status pending"):
            valid_order.mark_as_delivered(datetime.now())

    def test_order_cancel_success(self, valid_order):
        """Тест успешной отмены заказа."""
        valid_order.cancel()
        assert valid_order.status == OrderStatus.CANCELLED

    def test_order_cancel_invalid_status_raises_error(self, valid_order):
        """Тест что нельзя отменить доставленный заказ."""
        valid_order.status = OrderStatus.DELIVERED
        
        with pytest.raises(ValueError, match="Cannot cancel order with status delivered"):
            valid_order.cancel()

    def test_order_total_amount_empty_items(self, customer_info):
        """Тест расчета суммы для заказа без позиций."""
        # Создаем заказ в обход валидации для тестирования логики
        order = object.__new__(Order)
        order.items = []
        
        total = order.total_amount
        assert total.amount == Decimal("0")
        assert total.currency == "KZT" 