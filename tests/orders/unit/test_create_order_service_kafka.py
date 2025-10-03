"""
Unit-тесты для CreateOrderService с интеграцией Kafka продюсера.
Проверяют отправку события order.created согласно ТЗ.
"""
import uuid
from datetime import datetime
from decimal import Decimal
from unittest.mock import Mock, patch, call
import pytest
from django.test import TestCase, TransactionTestCase
from django.db import transaction

from apps.orders.services.create_order import CreateOrderService, OrderCreationError
from apps.orders.domain.entities import Order, OrderStatus, OrderId
from apps.orders.dtos import CreateOrderInDTO, CreateOrderItemInDTO
from apps.catalog.domain.entities import Product, ProductId, Money
from apps.core.events import OrderEvent


class TestCreateOrderServiceKafka(TransactionTestCase):
    """
    Тесты для проверки интеграции CreateOrderService с Kafka.
    Используем TransactionTestCase для тестирования transaction.on_commit.
    """

    def setUp(self):
        """Настройка тестового окружения."""
        # Мок-репозитории
        self.mock_order_repo = Mock()
        self.mock_product_repo = Mock()
        
        # Создаем сервис с мок-репозиториями
        self.service = CreateOrderService(
            order_repo=self.mock_order_repo,
            product_repo=self.mock_product_repo
        )
        
        # Тестовые данные
        self.test_user_id = 123
        self.test_product_id = 456
        self.test_sku = "SKU-TEST-001"
        
        # Мок-продукт
        self.mock_product = Mock()
        self.mock_product.id = ProductId(self.test_product_id)
        self.mock_product.name = "Test Product"
        self.mock_product.sku = self.test_sku
        self.mock_product.is_active = True
        self.mock_product.stock = 10
        self.mock_product.price = Money(Decimal('29.99'))
        
        # Мок-заказ (результат создания)
        self.mock_saved_order = Mock()
        self.mock_saved_order.id = OrderId(789)
        self.mock_saved_order.order_number = "ORD-TEST123"
        self.mock_saved_order.user_id = self.test_user_id
        self.mock_saved_order.status = OrderStatus.PENDING
        self.mock_saved_order.total_amount = Money(Decimal('59.98'))
        self.mock_saved_order.items_count = 2
        self.mock_saved_order.created_at = datetime.now()
        self.mock_saved_order.updated_at = datetime.now()
        self.mock_saved_order.paid_at = None
        self.mock_saved_order.delivered_at = None
        
        # Мок-позиции заказа
        self.mock_order_item = Mock()
        self.mock_order_item.product_snapshot.sku = self.test_sku
        self.mock_saved_order.items = [self.mock_order_item, self.mock_order_item]
        
        # Мок-информация о покупателе
        self.mock_customer_info = Mock()
        self.mock_customer_info.full_name = "Test User"
        self.mock_customer_info.phone = "+77771234567"
        self.mock_customer_info.address = "Test Address"
        self.mock_saved_order.customer_info = self.mock_customer_info
        
        # DTO для создания заказа
        self.create_order_dto = CreateOrderInDTO(
            user_id=self.test_user_id,
            full_name="Test User",
            phone="+77771234567",
            address="Test Address",
            items=[
                CreateOrderItemInDTO(
                    product_id=self.test_product_id,
                    quantity=2
                )
            ]
        )

    @patch('apps.orders.services.create_order.send_kafka_event')
    @patch('apps.orders.services.create_order.create_order_event')
    def test_successful_order_creation_sends_kafka_event(
        self, 
        mock_create_event, 
        mock_send_event
    ):
        """
        Тест проверяет, что при успешном создании заказа отправляется 
        событие order.created в Kafka с правильной структурой.
        """
        # Настройка моков
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_order_repo.create.return_value = self.mock_saved_order
        
        # Мок события
        mock_event = Mock()
        mock_create_event.return_value = mock_event
        mock_send_event.return_value = True
        
        # Выполнение
        with patch('apps.orders.services.create_order.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'order_events': 'test.order.events'}
            result = self.service.execute(self.create_order_dto)
        
        # Проверки
        # 1. Заказ создан успешно
        self.assertIsNotNone(result)
        self.mock_order_repo.create.assert_called_once()
        
        # 2. Событие создано с правильными параметрами
        mock_create_event.assert_called_once()
        call_kwargs = mock_create_event.call_args[1]
        
        # Проверяем основные поля события
        self.assertEqual(call_kwargs['event_type'], OrderEvent.EventTypes.ORDER_CREATED)
        self.assertEqual(call_kwargs['order_id'], 789)
        self.assertEqual(call_kwargs['user_id'], self.test_user_id)
        self.assertEqual(call_kwargs['total_amount'], float(59.98))
        self.assertEqual(call_kwargs['status'], OrderStatus.PENDING.value)
        self.assertEqual(call_kwargs['currency'], 'KZT')
        self.assertEqual(call_kwargs['item_skus'], [self.test_sku, self.test_sku])
        self.assertEqual(call_kwargs['order_number'], "ORD-TEST123")
        
        # Проверяем структуру согласно ТЗ
        self.assertIn('event_id', call_kwargs)
        self.assertEqual(call_kwargs['event_name'], 'order.created')
        self.assertEqual(call_kwargs['event_version'], '1.0')
        self.assertIn('produced_at', call_kwargs)
        
        # 3. Событие отправлено в правильный топик
        mock_send_event.assert_called_once_with(
            topic='test.order.events',
            event=mock_event,
            key='order_789',
            async_send=True
        )

    @patch('apps.orders.services.create_order.send_kafka_event')
    @patch('apps.orders.services.create_order.create_order_event')
    @patch('apps.orders.services.create_order.logger')
    def test_kafka_send_failure_does_not_affect_order_creation(
        self, 
        mock_logger, 
        mock_create_event, 
        mock_send_event
    ):
        """
        Тест проверяет, что ошибка отправки в Kafka не влияет на создание заказа.
        """
        # Настройка моков
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_order_repo.create.return_value = self.mock_saved_order
        
        # Мок события и неудачной отправки
        mock_event = Mock()
        mock_create_event.return_value = mock_event
        mock_send_event.return_value = False  # Отправка не удалась
        
        # Выполнение
        with patch('apps.orders.services.create_order.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'order_events': 'test.order.events'}
            result = self.service.execute(self.create_order_dto)
        
        # Проверки
        # 1. Заказ создан успешно несмотря на ошибку Kafka
        self.assertIsNotNone(result)
        self.mock_order_repo.create.assert_called_once()
        
        # 2. Событие попытались отправить
        mock_send_event.assert_called_once()
        
        # 3. Ошибка залогирована
        mock_logger.error.assert_called()

    @patch('apps.orders.services.create_order.send_kafka_event')
    @patch('apps.orders.services.create_order.create_order_event')
    @patch('apps.orders.services.create_order.logger')
    def test_kafka_exception_does_not_affect_order_creation(
        self, 
        mock_logger, 
        mock_create_event, 
        mock_send_event
    ):
        """
        Тест проверяет, что исключение в Kafka коде не влияет на создание заказа.
        """
        # Настройка моков
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_order_repo.create.return_value = self.mock_saved_order
        
        # Мок исключения в Kafka коде
        mock_create_event.side_effect = Exception("Kafka connection error")
        
        # Выполнение
        result = self.service.execute(self.create_order_dto)
        
        # Проверки
        # 1. Заказ создан успешно
        self.assertIsNotNone(result)
        self.mock_order_repo.create.assert_called_once()
        
        # 2. Исключение залогировано
        mock_logger.error.assert_called()
        log_call = mock_logger.error.call_args[0][0]
        self.assertIn("Error sending order created event", log_call)

    @patch('apps.orders.services.create_order.send_kafka_event')
    def test_kafka_event_not_sent_on_validation_error(self, mock_send_event):
        """
        Тест проверяет, что событие Kafka не отправляется при ошибке валидации.
        """
        # Настройка мока - продукт не найден
        self.mock_product_repo.get_by_id.return_value = None
        
        # Выполнение и проверка исключения
        with self.assertRaises(Exception):  # ProductNotAvailableError
            self.service.execute(self.create_order_dto)
        
        # Проверки
        # 1. Заказ не создан
        self.mock_order_repo.create.assert_not_called()
        
        # 2. Событие Kafka не отправлено
        mock_send_event.assert_not_called()

    @patch('apps.orders.services.create_order.send_kafka_event')
    @patch('apps.orders.services.create_order.create_order_event')
    def test_kafka_event_structure_matches_tz_requirements(
        self, 
        mock_create_event, 
        mock_send_event
    ):
        """
        Тест проверяет, что структура события соответствует требованиям ТЗ.
        """
        # Настройка моков
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_order_repo.create.return_value = self.mock_saved_order
        mock_send_event.return_value = True
        
        # Выполнение
        with patch('apps.orders.services.create_order.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'order_events': 'test.order.events'}
            self.service.execute(self.create_order_dto)
        
        # Проверяем структуру события согласно ТЗ
        call_kwargs = mock_create_event.call_args[1]
        
        # Структура из ТЗ:
        # {
        #   "event_id": "uuid4",
        #   "event_name": "order.created", 
        #   "event_version": "1.0",
        #   "produced_at": "iso_timestamp_utc",
        #   "payload": {
        #     "order_id": 123,
        #     "user_id": 45,
        #     "total_amount": "99.99",
        #     "currency": "KZT", 
        #     "item_skus": ["SKU-001", "SKU-002"]
        #   }
        # }
        
        # Проверяем обязательные поля верхнего уровня
        required_top_level_fields = ['event_id', 'event_name', 'event_version', 'produced_at']
        for field in required_top_level_fields:
            self.assertIn(field, call_kwargs, f"Missing required field: {field}")
        
        # Проверяем значения полей
        self.assertEqual(call_kwargs['event_name'], 'order.created')
        self.assertEqual(call_kwargs['event_version'], '1.0')
        
        # Проверяем payload поля (они переданы как дополнительные kwargs)
        payload_fields = ['order_id', 'user_id', 'total_amount', 'currency', 'item_skus']
        for field in payload_fields:
            self.assertIn(field, call_kwargs, f"Missing required payload field: {field}")
        
        # Проверяем типы данных
        self.assertIsInstance(call_kwargs['order_id'], int)
        self.assertIsInstance(call_kwargs['user_id'], int)
        self.assertIsInstance(call_kwargs['total_amount'], float)
        self.assertIsInstance(call_kwargs['currency'], str)
        self.assertIsInstance(call_kwargs['item_skus'], list)

    @patch('apps.orders.services.create_order.transaction')
    @patch('apps.orders.services.create_order.send_kafka_event')
    def test_kafka_event_sent_after_transaction_commit(
        self, 
        mock_send_event, 
        mock_transaction
    ):
        """
        Тест проверяет, что событие Kafka отправляется через transaction.on_commit.
        """
        # Настройка моков
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_order_repo.create.return_value = self.mock_saved_order
        
        # Выполнение
        self.service.execute(self.create_order_dto)
        
        # Проверки
        # 1. transaction.on_commit был вызван
        mock_transaction.on_commit.assert_called_once()
        
        # 2. Получаем функцию, переданную в on_commit
        on_commit_callback = mock_transaction.on_commit.call_args[0][0]
        
        # 3. Проверяем, что это lambda функция для отправки события
        self.assertTrue(callable(on_commit_callback))
        
        # 4. Вызываем callback и проверяем, что событие отправлено
        with patch('apps.orders.services.create_order.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'order_events': 'test.order.events'}
            mock_send_event.return_value = True
            on_commit_callback()
        
        # 5. Проверяем, что send_kafka_event был вызван после commit
        mock_send_event.assert_called_once()
