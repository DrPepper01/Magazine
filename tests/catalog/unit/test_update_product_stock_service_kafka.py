"""
Unit-тесты для UpdateProductStockService с интеграцией Kafka продюсера.
Проверяют отправку события product.stock_changed согласно ТЗ.
"""
from decimal import Decimal
from unittest.mock import Mock, patch, call
import pytest
from django.test import TestCase, TransactionTestCase

from apps.catalog.services.product.update_product_stock import (
    UpdateProductStockService,
    InsufficientStockError
)
from apps.catalog.domain.entities import Product, ProductId, Money, CategoryId
from apps.catalog.dtos.product_dtos import ProductDetailOutDTO
from apps.core.events import CatalogEvent


class TestUpdateProductStockServiceKafka(TransactionTestCase):
    """
    Тесты для проверки интеграции UpdateProductStockService с Kafka.
    Используем TransactionTestCase для тестирования transaction.on_commit.
    """

    def setUp(self):
        """Настройка тестового окружения."""
        # Мок-репозиторий
        self.mock_product_repo = Mock()
        
        # Создаем сервис с мок-репозиторием
        self.service = UpdateProductStockService(
            product_repo=self.mock_product_repo
        )
        
        # Тестовые данные
        self.test_product_id = 123
        self.test_sku = "SKU-TEST-001"
        
        # Мок-продукт (текущее состояние)
        self.mock_product = Mock()
        self.mock_product.id = ProductId(self.test_product_id)
        self.mock_product.name = "Test Product"
        self.mock_product.slug = "test-product"
        self.mock_product.sku = self.test_sku
        self.mock_product.barcode = "1234567890123"
        self.mock_product.description = "Test Description"
        self.mock_product.price = Money(Decimal('29.99'))
        self.mock_product.sale_price = None
        self.mock_product.cost_price = Money(Decimal('15.00'))
        self.mock_product.stock = 10  # Текущий остаток
        self.mock_product.is_active = True
        self.mock_product.category_id = CategoryId(456)
        self.mock_product.brand_id = None
        self.mock_product.attributes = {}
        self.mock_product.images = []
        
        # Мок-категория
        self.mock_category = Mock()
        self.mock_category.name = "Test Category"
        self.mock_product.category = self.mock_category
        self.mock_product.brand = None
        
        # Мок-продукт после обновления
        self.mock_updated_product = Mock()
        self.mock_updated_product.id = ProductId(self.test_product_id)
        self.mock_updated_product.name = "Test Product"
        self.mock_updated_product.slug = "test-product"
        self.mock_updated_product.sku = self.test_sku
        self.mock_updated_product.barcode = "1234567890123"
        self.mock_updated_product.description = "Test Description"
        self.mock_updated_product.price = Money(Decimal('29.99'))
        self.mock_updated_product.sale_price = None
        self.mock_updated_product.cost_price = Money(Decimal('15.00'))
        self.mock_updated_product.stock = 8  # Обновленный остаток
        self.mock_updated_product.is_active = True
        self.mock_updated_product.category_id = CategoryId(456)
        self.mock_updated_product.brand_id = None
        self.mock_updated_product.attributes = {}
        self.mock_updated_product.images = []
        self.mock_updated_product.category = self.mock_category
        self.mock_updated_product.brand = None
        self.mock_updated_product.created_at = "2024-01-01T00:00:00Z"
        self.mock_updated_product.updated_at = "2024-01-01T00:00:00Z"

    @patch('apps.catalog.services.product.update_product_stock.send_kafka_event')
    @patch('apps.catalog.services.product.update_product_stock.create_product_stock_changed_event')
    def test_successful_stock_update_sends_kafka_event(
        self, 
        mock_create_event, 
        mock_send_event
    ):
        """
        Тест проверяет, что при успешном обновлении остатков отправляется 
        событие product.stock_changed в Kafka с правильной структурой.
        """
        # Настройка моков
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_product_repo.update_stock.return_value = self.mock_updated_product
        
        # Мок события
        mock_event = Mock()
        mock_create_event.return_value = mock_event
        mock_send_event.return_value = True
        
        # Выполнение - уменьшение остатков на 2
        quantity_delta = -2
        with patch('apps.catalog.services.product.update_product_stock.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'product_events': 'test.product.events'}
            result = self.service.execute(
                product_id=self.test_product_id,
                quantity_delta=quantity_delta
            )
        
        # Проверки
        # 1. Продукт получен по ID
        self.mock_product_repo.get_by_id.assert_called_once_with(ProductId(self.test_product_id))
        
        # 2. Остатки обновлены
        self.mock_product_repo.update_stock.assert_called_once_with(
            product_id=ProductId(self.test_product_id),
            quantity_delta=quantity_delta
        )
        
        # 3. Событие создано с правильными параметрами
        mock_create_event.assert_called_once_with(
            product_id=self.test_product_id,
            sku=self.test_sku,
            old_stock=10,  # Исходный остаток
            new_stock=8    # Новый остаток
        )
        
        # 4. Событие отправлено в правильный топик
        mock_send_event.assert_called_once_with(
            topic='test.product.events',
            event=mock_event,
            key=f'product_{self.test_product_id}',
            async_send=True
        )
        
        # 5. Возвращен правильный DTO
        self.assertIsInstance(result, ProductDetailOutDTO)
        self.assertEqual(result.id, self.test_product_id)
        self.assertEqual(result.sku, self.test_sku)
        self.assertEqual(result.stock, 8)

    @patch('apps.catalog.services.product.update_product_stock.send_kafka_event')
    @patch('apps.catalog.services.product.update_product_stock.create_product_stock_changed_event')
    @patch('apps.catalog.services.product.update_product_stock.logger')
    def test_kafka_send_failure_does_not_affect_stock_update(
        self, 
        mock_logger, 
        mock_create_event, 
        mock_send_event
    ):
        """
        Тест проверяет, что ошибка отправки в Kafka не влияет на обновление остатков.
        """
        # Настройка моков
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_product_repo.update_stock.return_value = self.mock_updated_product
        
        # Мок события и неудачной отправки
        mock_event = Mock()
        mock_create_event.return_value = mock_event
        mock_send_event.return_value = False  # Отправка не удалась
        
        # Выполнение
        with patch('apps.catalog.services.product.update_product_stock.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'product_events': 'test.product.events'}
            result = self.service.execute(
                product_id=self.test_product_id,
                quantity_delta=-2
            )
        
        # Проверки
        # 1. Остатки обновлены успешно несмотря на ошибку Kafka
        self.mock_product_repo.update_stock.assert_called_once()
        self.assertIsInstance(result, ProductDetailOutDTO)
        
        # 2. Событие попытались отправить
        mock_send_event.assert_called_once()
        
        # 3. Ошибка залогирована
        mock_logger.error.assert_called()

    @patch('apps.catalog.services.product.update_product_stock.send_kafka_event')
    @patch('apps.catalog.services.product.update_product_stock.create_product_stock_changed_event')
    @patch('apps.catalog.services.product.update_product_stock.logger')
    def test_kafka_exception_does_not_affect_stock_update(
        self, 
        mock_logger, 
        mock_create_event, 
        mock_send_event
    ):
        """
        Тест проверяет, что исключение в Kafka коде не влияет на обновление остатков.
        """
        # Настройка моков
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_product_repo.update_stock.return_value = self.mock_updated_product
        
        # Мок исключения в Kafka коде
        mock_create_event.side_effect = Exception("Kafka connection error")
        
        # Выполнение
        result = self.service.execute(
            product_id=self.test_product_id,
            quantity_delta=-2
        )
        
        # Проверки
        # 1. Остатки обновлены успешно
        self.mock_product_repo.update_stock.assert_called_once()
        self.assertIsInstance(result, ProductDetailOutDTO)
        
        # 2. Исключение залогировано
        mock_logger.error.assert_called()
        log_call = mock_logger.error.call_args[0][0]
        self.assertIn("Error sending product stock changed event", log_call)

    @patch('apps.catalog.services.product.update_product_stock.send_kafka_event')
    def test_kafka_event_not_sent_on_product_not_found(self, mock_send_event):
        """
        Тест проверяет, что событие Kafka не отправляется при ошибке валидации.
        """
        # Настройка мока - продукт не найден
        self.mock_product_repo.get_by_id.return_value = None
        
        # Выполнение и проверка исключения
        with self.assertRaises(ValueError):
            self.service.execute(
                product_id=self.test_product_id,
                quantity_delta=-2
            )
        
        # Проверки
        # 1. Остатки не обновлены
        self.mock_product_repo.update_stock.assert_not_called()
        
        # 2. Событие Kafka не отправлено
        mock_send_event.assert_not_called()

    def test_insufficient_stock_error_handling(self):
        """
        Тест проверяет обработку ошибки недостаточных остатков.
        """
        # Настройка мока - недостаточно остатков
        self.mock_product.stock = 5
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        
        # Выполнение и проверка исключения
        with self.assertRaises(InsufficientStockError):
            self.service.execute(
                product_id=self.test_product_id,
                quantity_delta=-10,  # Попытка уменьшить на больше чем есть
                allow_negative=False
            )
        
        # Проверки
        # Остатки не должны быть обновлены
        self.mock_product_repo.update_stock.assert_not_called()

    @patch('apps.catalog.services.product.update_product_stock.send_kafka_event')
    @patch('apps.catalog.services.product.update_product_stock.create_product_stock_changed_event')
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
        self.mock_product_repo.update_stock.return_value = self.mock_updated_product
        mock_send_event.return_value = True
        
        # Выполнение
        with patch('apps.catalog.services.product.update_product_stock.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'product_events': 'test.product.events'}
            self.service.execute(
                product_id=self.test_product_id,
                quantity_delta=-2
            )
        
        # Проверяем параметры создания события согласно ТЗ
        call_kwargs = mock_create_event.call_args[1]
        
        # Структура из ТЗ:
        # {
        #   "event_id": "uuid4",
        #   "event_name": "product.stock_changed",
        #   "event_version": "1.0",
        #   "produced_at": "iso_timestamp_utc",
        #   "payload": {
        #     "product_id": 789,
        #     "sku": "SKU-XYZ",
        #     "old_stock": 10,
        #     "new_stock": 9
        #   }
        # }
        
        # Проверяем обязательные поля payload
        required_fields = ['product_id', 'sku', 'old_stock', 'new_stock']
        for field in required_fields:
            self.assertIn(field, call_kwargs, f"Missing required field: {field}")
        
        # Проверяем значения полей
        self.assertEqual(call_kwargs['product_id'], self.test_product_id)
        self.assertEqual(call_kwargs['sku'], self.test_sku)
        self.assertEqual(call_kwargs['old_stock'], 10)
        self.assertEqual(call_kwargs['new_stock'], 8)
        
        # Проверяем типы данных
        self.assertIsInstance(call_kwargs['product_id'], int)
        self.assertIsInstance(call_kwargs['sku'], str)
        self.assertIsInstance(call_kwargs['old_stock'], int)
        self.assertIsInstance(call_kwargs['new_stock'], int)

    @patch('apps.catalog.services.product.update_product_stock.transaction')
    @patch('apps.catalog.services.product.update_product_stock.send_kafka_event')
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
        self.mock_product_repo.update_stock.return_value = self.mock_updated_product
        
        # Выполнение
        self.service.execute(
            product_id=self.test_product_id,
            quantity_delta=-2
        )
        
        # Проверки
        # 1. transaction.on_commit был вызван
        mock_transaction.on_commit.assert_called_once()
        
        # 2. Получаем функцию, переданную в on_commit
        on_commit_callback = mock_transaction.on_commit.call_args[0][0]
        
        # 3. Проверяем, что это функция для отправки события
        self.assertTrue(callable(on_commit_callback))
        
        # 4. Вызываем callback и проверяем, что событие отправлено
        with patch('apps.catalog.services.product.update_product_stock.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'product_events': 'test.product.events'}
            mock_send_event.return_value = True
            on_commit_callback()
        
        # 5. Проверяем, что send_kafka_event был вызван после commit
        mock_send_event.assert_called_once()

    @patch('apps.catalog.services.product.update_product_stock.send_kafka_event')
    @patch('apps.catalog.services.product.update_product_stock.create_product_stock_changed_event')
    def test_positive_stock_change_event(
        self, 
        mock_create_event, 
        mock_send_event
    ):
        """
        Тест проверяет отправку события при увеличении остатков.
        """
        # Настройка моков - увеличение остатков
        self.mock_updated_product.stock = 15  # Увеличили с 10 до 15
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_product_repo.update_stock.return_value = self.mock_updated_product
        
        mock_event = Mock()
        mock_create_event.return_value = mock_event
        mock_send_event.return_value = True
        
        # Выполнение - увеличение остатков на 5
        quantity_delta = 5
        with patch('apps.catalog.services.product.update_product_stock.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'product_events': 'test.product.events'}
            result = self.service.execute(
                product_id=self.test_product_id,
                quantity_delta=quantity_delta
            )
        
        # Проверки
        # Событие создано с правильными параметрами для увеличения
        mock_create_event.assert_called_once_with(
            product_id=self.test_product_id,
            sku=self.test_sku,
            old_stock=10,  # Исходный остаток
            new_stock=15   # Увеличенный остаток
        )

    @patch('apps.catalog.services.product.update_product_stock.send_kafka_event')
    @patch('apps.catalog.services.product.update_product_stock.create_product_stock_changed_event')
    def test_zero_stock_to_positive_stock_event(
        self, 
        mock_create_event, 
        mock_send_event
    ):
        """
        Тест проверяет особый случай: товар снова в наличии (0 → положительное число).
        Этот случай важен для catalog consumer согласно ТЗ.
        """
        # Настройка моков - товар был не в наличии, стал в наличии
        self.mock_product.stock = 0  # Было 0
        self.mock_updated_product.stock = 5  # Стало 5
        self.mock_product_repo.get_by_id.return_value = self.mock_product
        self.mock_product_repo.update_stock.return_value = self.mock_updated_product
        
        mock_event = Mock()
        mock_create_event.return_value = mock_event
        mock_send_event.return_value = True
        
        # Выполнение - пополнение товара
        quantity_delta = 5
        with patch('apps.catalog.services.product.update_product_stock.settings') as mock_settings:
            mock_settings.KAFKA_TOPICS = {'product_events': 'test.product.events'}
            result = self.service.execute(
                product_id=self.test_product_id,
                quantity_delta=quantity_delta
            )
        
        # Проверки
        # Событие создано с параметрами "снова в наличии"
        mock_create_event.assert_called_once_with(
            product_id=self.test_product_id,
            sku=self.test_sku,
            old_stock=0,  # Не было в наличии
            new_stock=5   # Снова в наличии!
        )
        
        # Это событие будет обработано catalog consumer для уведомлений
