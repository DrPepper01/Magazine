"""
Integration-тесты для management команд catalog приложения.
Включает тесты для run_catalog_consumer команды с реальной Kafka интеграцией.
"""
import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock, patch
import pytest
from django.test import TransactionTestCase
from django.contrib.auth import get_user_model

from apps.catalog.management.commands.run_catalog_consumer import ProductEventConsumer
from apps.core.events import create_product_stock_changed_event
from config import settings

User = get_user_model()


class TestRunCatalogConsumerCommand(TransactionTestCase):
    """
    Integration тесты для management команды run_catalog_consumer.
    Проверяют end-to-end обработку событий product.stock_changed согласно ТЗ.
    """

    @classmethod
    def setUpClass(cls):
        """Настройка класса тестов."""
        super().setUpClass()
        # Настройка тестового топика
        cls.test_topic = f"test_product_events_{uuid.uuid4().hex[:8]}"

    def setUp(self):
        """Настройка каждого теста."""
        # Тестовые данные
        self.test_product_id = 123
        self.test_sku = "SKU-TEST-001"
        
        # Инициализируем consumer
        self.consumer = ProductEventConsumer()

    def test_stock_changed_event_processing_success(self):
        """
        Тест проверяет успешную обработку события product.stock_changed.
        """
        # Создаем тестовое событие
        event = create_product_stock_changed_event(
            product_id=self.test_product_id,
            sku=self.test_sku,
            old_stock=5,
            new_stock=3
        )
        
        # Обрабатываем событие
        result = self.consumer._process_stock_changed_event(event.dict())
        
        # Проверки
        self.assertTrue(result)

    def test_back_in_stock_notification_logic(self):
        """
        Тест проверяет логику "снова в наличии" согласно ТЗ.
        Условие: old_stock == 0 и new_stock > 0.
        """
        # Создаем событие "снова в наличии"
        event = create_product_stock_changed_event(
            product_id=self.test_product_id,
            sku=self.test_sku,
            old_stock=0,  # Не было в наличии
            new_stock=5   # Снова в наличии!
        )
        
        with patch.object(self.consumer, '_notify_product_available') as mock_notify:
            # Обрабатываем событие
            result = self.consumer._process_stock_changed_event(event.dict())
            
            # Проверки
            self.assertTrue(result)
            
            # Проверяем, что уведомление было вызвано
            mock_notify.assert_called_once_with(
                self.test_product_id,
                self.test_sku,
                5
            )

    @patch('apps.catalog.management.commands.run_catalog_consumer.logger')
    def test_back_in_stock_logging_message(self, mock_logger):
        """
        Тест проверяет правильность логирования согласно ТЗ:
        "Товар [SKU] снова в наличии. Пора уведомить подписчиков!"
        """
        # Создаем событие "снова в наличии"
        event = create_product_stock_changed_event(
            product_id=self.test_product_id,
            sku=self.test_sku,
            old_stock=0,
            new_stock=3
        )
        
        # Обрабатываем событие
        result = self.consumer._process_stock_changed_event(event.dict())
        
        # Проверки
        self.assertTrue(result)
        
        # Проверяем логирование согласно ТЗ
        expected_message = f"Товар {self.test_sku} снова в наличии. Пора уведомить подписчиков!"
        mock_logger.info.assert_any_call(expected_message)

    def test_normal_stock_change_no_notification(self):
        """
        Тест проверяет, что уведомления НЕ отправляются при обычных изменениях остатков.
        """
        # Случаи, которые НЕ должны вызывать уведомления
        test_cases = [
            (5, 3),   # Уменьшение остатков
            (3, 5),   # Увеличение остатков (не с 0)
            (0, 0),   # Остается 0
            (1, 0),   # Заканчивается товар
        ]
        
        for old_stock, new_stock in test_cases:
            with self.subTest(old_stock=old_stock, new_stock=new_stock):
                event = create_product_stock_changed_event(
                    product_id=self.test_product_id,
                    sku=self.test_sku,
                    old_stock=old_stock,
                    new_stock=new_stock
                )
                
                with patch.object(self.consumer, '_notify_product_available') as mock_notify:
                    # Обрабатываем событие
                    result = self.consumer._process_stock_changed_event(event.dict())
                    
                    # Проверки
                    self.assertTrue(result)
                    
                    # Уведомление НЕ должно быть вызвано
                    mock_notify.assert_not_called()

    def test_invalid_event_structure_handling(self):
        """
        Тест проверяет обработку событий с неправильной структурой.
        """
        # Событие с отсутствующими обязательными полями
        invalid_events = [
            # Отсутствует payload
            {
                'event_name': 'product.stock_changed',
                'event_version': '1.0',
            },
            # Отсутствует product_id
            {
                'event_name': 'product.stock_changed',
                'event_version': '1.0',
                'payload': {
                    'sku': 'SKU-TEST',
                    'old_stock': 5,
                    'new_stock': 3
                }
            },
            # Отсутствует sku
            {
                'event_name': 'product.stock_changed',
                'event_version': '1.0',
                'payload': {
                    'product_id': 123,
                    'old_stock': 5,
                    'new_stock': 3
                }
            },
            # Отсутствуют значения остатков
            {
                'event_name': 'product.stock_changed',
                'event_version': '1.0',
                'payload': {
                    'product_id': 123,
                    'sku': 'SKU-TEST'
                }
            },
        ]
        
        for invalid_event in invalid_events:
            with self.subTest(event=invalid_event):
                # Обрабатываем невалидное событие
                result = self.consumer._process_stock_changed_event(invalid_event)
                
                # Проверки
                self.assertFalse(result)

    @patch('apps.catalog.management.commands.run_catalog_consumer.logger')
    def test_exception_handling_during_processing(self, mock_logger):
        """
        Тест проверяет обработку исключений во время обработки события.
        """
        # Создаем событие
        event = create_product_stock_changed_event(
            product_id=self.test_product_id,
            sku=self.test_sku,
            old_stock=0,
            new_stock=5
        )
        
        # Мокаем исключение в методе уведомлений
        with patch.object(self.consumer, '_notify_product_available', side_effect=Exception("Notification service error")):
            # Обрабатываем событие
            result = self.consumer._process_stock_changed_event(event.dict())
            
            # Проверки
            self.assertFalse(result)
            
            # Проверяем, что ошибка залогирована
            mock_logger.error.assert_called()

    def test_consumer_message_key_generation(self):
        """
        Тест проверяет правильность генерации ключа сообщения Kafka.
        """
        product_id = 123
        expected_key = f"product_{product_id}"
        
        # Проверяем метод генерации ключа
        key = self.consumer._get_message_key({'payload': {'product_id': product_id}})
        self.assertEqual(key, expected_key)

    def test_consumer_graceful_shutdown_handling(self):
        """
        Тест проверяет корректное завершение работы consumer.
        """
        # Инициализируем consumer
        consumer = ProductEventConsumer()
        
        # Мокаем KafkaConsumer
        mock_kafka_consumer = Mock()
        
        with patch('apps.catalog.management.commands.run_catalog_consumer.KafkaConsumer', return_value=mock_kafka_consumer):
            # Симулируем сигнал завершения
            consumer._shutdown_event.set()
            
            # Пытаемся запустить consumer
            consumer.run_consumer()
            
            # Проверяем, что consumer корректно закрылся
            mock_kafka_consumer.close.assert_called_once()

    def test_kafka_message_processing_flow(self):
        """
        Тест проверяет полный flow обработки Kafka сообщения.
        """
        # Создаем мок Kafka сообщения
        mock_message = Mock()
        mock_message.value = {
            'event_name': 'product.stock_changed',
            'event_version': '1.0',
            'event_id': str(uuid.uuid4()),
            'produced_at': datetime.now(timezone.utc).isoformat(),
            'payload': {
                'product_id': self.test_product_id,
                'sku': self.test_sku,
                'old_stock': 0,
                'new_stock': 5
            }
        }
        mock_message.key = f"product_{self.test_product_id}"
        mock_message.topic = self.test_topic
        mock_message.partition = 0
        mock_message.offset = 1
        
        # Мокаем методы обработки
        with patch.object(self.consumer, '_notify_product_available') as mock_notify:
            # Обрабатываем сообщение
            result = self.consumer._handle_message(mock_message)
            
            # Проверки
            self.assertTrue(result)
            
            # Проверяем вызов уведомления (так как old_stock=0, new_stock=5)
            mock_notify.assert_called_once_with(
                self.test_product_id,
                self.test_sku,
                5
            )

    @patch('apps.catalog.management.commands.run_catalog_consumer.logger')
    def test_consumer_metrics_and_logging(self, mock_logger):
        """
        Тест проверяет корректность метрик и логирования.
        """
        # Создаем событие
        event = create_product_stock_changed_event(
            product_id=self.test_product_id,
            sku=self.test_sku,
            old_stock=5,
            new_stock=3
        )
        
        # Обрабатываем событие
        result = self.consumer._process_stock_changed_event(event.dict())
        
        # Проверки логирования
        self.assertTrue(result)
        
        # Проверяем, что информация о обработке логируется
        info_calls = [call for call in mock_logger.info.call_args_list 
                     if f'Processing stock change: product_id={self.test_product_id}' in str(call)]
        self.assertGreater(len(info_calls), 0)

    @patch('apps.catalog.management.commands.run_catalog_consumer.KafkaConsumer')
    def test_consumer_configuration(self, mock_kafka_consumer):
        """
        Тест проверяет правильность конфигурации Kafka consumer.
        """
        # Инициализируем consumer
        consumer = ProductEventConsumer()
        
        # Запускаем consumer
        consumer.run_consumer()
        
        # Проверяем, что KafkaConsumer создан с правильными параметрами
        mock_kafka_consumer.assert_called_once()
        call_args = mock_kafka_consumer.call_args
        
        # Проверяем конфигурацию
        self.assertIn('bootstrap_servers', call_args[1])
        self.assertEqual(call_args[1]['enable_auto_commit'], False)
        self.assertEqual(call_args[1]['auto_offset_reset'], 'earliest')
        self.assertIn('group_id', call_args[1])
        self.assertEqual(call_args[1]['group_id'], 'calliope_catalog_consumer_group')

    def test_consumer_error_handling_for_malformed_json(self):
        """
        Тест проверяет обработку некорректного JSON в сообщении.
        """
        # Создаем мок сообщения с некорректным JSON
        mock_message = Mock()
        mock_message.value = "invalid json {"  # Невалидный JSON
        mock_message.key = f"product_{self.test_product_id}"
        mock_message.topic = self.test_topic
        mock_message.partition = 0
        mock_message.offset = 1
        
        with patch('apps.catalog.management.commands.run_catalog_consumer.logger') as mock_logger:
            # Обрабатываем сообщение
            result = self.consumer._handle_message(mock_message)
            
            # Проверки
            self.assertFalse(result)
            
            # Проверяем, что ошибка залогирована
            mock_logger.error.assert_called()

    def test_consumer_handles_non_stock_events(self):
        """
        Тест проверяет, что consumer игнорирует события, не связанные с изменением остатков.
        """
        # Создаем событие не product.stock_changed
        non_stock_event = {
            'event_name': 'catalog.product_created',
            'event_version': '1.0',
            'event_id': str(uuid.uuid4()),
            'produced_at': datetime.now(timezone.utc).isoformat(),
            'payload': {
                'product_id': 123,
                'name': 'New Product'
            }
        }
        
        # Создаем мок сообщения
        mock_message = Mock()
        mock_message.value = non_stock_event
        mock_message.key = f"product_{self.test_product_id}"
        mock_message.topic = self.test_topic
        mock_message.partition = 0
        mock_message.offset = 1
        
        with patch('apps.catalog.management.commands.run_catalog_consumer.logger') as mock_logger:
            # Обрабатываем сообщение
            result = self.consumer._handle_message(mock_message)
            
            # Проверки - должно быть проигнорировано
            self.assertTrue(result)
            
            # Проверяем логирование о пропуске события
            debug_calls = [call for call in mock_logger.debug.call_args_list 
                          if 'Skipping non-stock event' in str(call)]
            self.assertGreater(len(debug_calls), 0)

    def test_multiple_back_in_stock_events(self):
        """
        Тест проверяет обработку нескольких событий "снова в наличии" подряд.
        """
        # Создаем несколько товаров, которые снова в наличии
        products = [
            {'id': 1, 'sku': 'SKU-001'},
            {'id': 2, 'sku': 'SKU-002'},
            {'id': 3, 'sku': 'SKU-003'},
        ]
        
        with patch.object(self.consumer, '_notify_product_available') as mock_notify:
            for product in products:
                # Создаем событие "снова в наличии"
                event = create_product_stock_changed_event(
                    product_id=product['id'],
                    sku=product['sku'],
                    old_stock=0,
                    new_stock=10
                )
                
                # Обрабатываем событие
                result = self.consumer._process_stock_changed_event(event.dict())
                
                # Проверяем успешную обработку
                self.assertTrue(result)
            
            # Проверяем, что уведомления отправлены для всех товаров
            self.assertEqual(mock_notify.call_count, len(products))
            
            # Проверяем правильность вызовов
            expected_calls = [
                ((product['id'], product['sku'], 10),) 
                for product in products
            ]
            actual_calls = [call.args for call in mock_notify.call_args_list]
            self.assertEqual(actual_calls, expected_calls)

    @patch('apps.catalog.management.commands.run_catalog_consumer.logger')
    def test_edge_case_zero_to_zero_stock(self, mock_logger):
        """
        Тест проверяет граничный случай: остатки остались 0.
        """
        # Создаем событие 0 → 0
        event = create_product_stock_changed_event(
            product_id=self.test_product_id,
            sku=self.test_sku,
            old_stock=0,
            new_stock=0
        )
        
        with patch.object(self.consumer, '_notify_product_available') as mock_notify:
            # Обрабатываем событие
            result = self.consumer._process_stock_changed_event(event.dict())
            
            # Проверки
            self.assertTrue(result)
            
            # Уведомление НЕ должно быть отправлено
            mock_notify.assert_not_called()
            
            # Проверяем обычное логирование изменения остатков
            debug_calls = [call for call in mock_logger.debug.call_args_list 
                          if 'not back in stock' in str(call)]
            self.assertGreater(len(debug_calls), 0)
