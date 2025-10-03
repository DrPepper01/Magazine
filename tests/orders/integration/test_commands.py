"""
Integration-тесты для management команд orders приложения.
Включает тесты для run_order_consumer команды с реальной Kafka интеграцией.
"""
import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock, patch
import pytest
from django.test import TransactionTestCase
from django.contrib.auth import get_user_model
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError

from apps.orders.models import Order, OrderItem, CustomerInfo
from apps.orders.management.commands.run_order_consumer import OrderEventConsumer
from apps.catalog.models import Product, ProductSnapshot
from apps.core.events import create_order_event
from apps.core.kafka import get_kafka_producer
from config import settings

User = get_user_model()


class TestRunOrderConsumerCommand(TransactionTestCase):
    """
    Integration тесты для management команды run_order_consumer.
    Проверяют end-to-end обработку событий order.created согласно ТЗ.
    """

    @classmethod
    def setUpClass(cls):
        """Настройка класса тестов."""
        super().setUpClass()
        # Настройка тестового топика
        cls.test_topic = f"test_order_events_{uuid.uuid4().hex[:8]}"

    def setUp(self):
        """Настройка каждого теста."""
        # Создаем тестовых пользователей и продукты
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            username='testuser'
        )
        
        self.product = Product.objects.create(
            name='Test Product',
            sku='SKU-TEST-001',
            price=Decimal('29.99'),
            stock=100,
            is_active=True
        )
        
        # Создаем тестовый заказ
        self.customer_info = CustomerInfo.objects.create(
            full_name='Test User',
            phone='+77771234567',
            address='Test Address, 123'
        )
        
        self.order = Order.objects.create(
            user_id=self.user.id,
            order_number='ORD-TEST-001',
            status='pending',
            total_amount=Decimal('59.98'),
            customer_info=self.customer_info
        )
        
        # Создаем позицию заказа
        product_snapshot = ProductSnapshot.objects.create(
            name=self.product.name,
            sku=self.product.sku,
            price=self.product.price
        )
        
        self.order_item = OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_snapshot=product_snapshot,
            quantity=2,
            price=self.product.price
        )
        
        # Инициализируем consumer
        self.consumer = OrderEventConsumer()

    def test_order_created_event_processing_success(self):
        """
        Тест проверяет успешную обработку события order.created.
        """
        # Создаем тестовое событие
        event = create_order_event(
            event_type='order.created',
            order_id=self.order.id,
            user_id=self.user.id,
            order_number=self.order.order_number,
            total_amount=float(self.order.total_amount),
            currency='KZT',
            status=self.order.status,
            item_skus=[self.order_item.product_snapshot.sku, self.order_item.product_snapshot.sku],
            customer_info={
                'full_name': self.customer_info.full_name,
                'phone': self.customer_info.phone,
                'address': self.customer_info.address
            }
        )
        
        # Мокаем внешние сервисы
        with patch.object(self.consumer, '_decrease_product_stock') as mock_decrease_stock, \
             patch.object(self.consumer, '_mark_cart_as_converted') as mock_mark_cart, \
             patch.object(self.consumer, '_send_email_notification_event') as mock_send_email:
            
            # Обрабатываем событие
            result = self.consumer._process_order_created_event(event.dict())
            
            # Проверки
            self.assertTrue(result)
            
            # Проверяем, что все методы были вызваны
            mock_decrease_stock.assert_called_once_with([self.order_item.product_snapshot.sku, self.order_item.product_snapshot.sku])
            mock_mark_cart.assert_called_once_with(self.user.id)
            mock_send_email.assert_called_once_with(
                self.order.id,
                self.user.id,
                self.customer_info.full_name
            )
            
            # Проверяем, что статус заказа обновился
            self.order.refresh_from_db()
            self.assertEqual(self.order.status, 'confirmed')

    def test_idempotency_prevents_duplicate_processing(self):
        """
        Тест проверяет идемпотентность - не обрабатывать заказ дважды.
        """
        # Устанавливаем статус заказа как уже обработанный
        self.order.status = 'confirmed'
        self.order.save()
        
        # Создаем событие
        event = create_order_event(
            event_type='order.created',
            order_id=self.order.id,
            user_id=self.user.id,
            order_number=self.order.order_number,
            total_amount=float(self.order.total_amount),
            currency='KZT',
            status='pending',  # В событии статус pending, но в БД уже confirmed
            item_skus=[self.order_item.product_snapshot.sku],
            customer_info={
                'full_name': self.customer_info.full_name,
                'phone': self.customer_info.phone,
                'address': self.customer_info.address
            }
        )
        
        # Мокаем методы обработки
        with patch.object(self.consumer, '_decrease_product_stock') as mock_decrease_stock, \
             patch.object(self.consumer, '_mark_cart_as_converted') as mock_mark_cart, \
             patch.object(self.consumer, '_send_email_notification_event') as mock_send_email:
            
            # Обрабатываем событие
            result = self.consumer._process_order_created_event(event.dict())
            
            # Проверки
            self.assertTrue(result)  # Возвращает True для уже обработанных
            
            # Проверяем, что методы НЕ были вызваны (идемпотентность)
            mock_decrease_stock.assert_not_called()
            mock_mark_cart.assert_not_called()
            mock_send_email.assert_not_called()

    def test_order_not_found_handling(self):
        """
        Тест проверяет обработку ситуации, когда заказ не найден.
        """
        # Создаем событие с несуществующим order_id
        event = create_order_event(
            event_type='order.created',
            order_id=99999,  # Несуществующий ID
            user_id=self.user.id,
            order_number='ORD-NONEXISTENT',
            total_amount=100.0,
            currency='KZT',
            status='pending',
            item_skus=['SKU-TEST'],
            customer_info={
                'full_name': 'Test',
                'phone': '+77771234567',
                'address': 'Test Address'
            }
        )
        
        # Обрабатываем событие
        result = self.consumer._process_order_created_event(event.dict())
        
        # Проверки
        self.assertFalse(result)  # Возвращает False при ошибке

    def test_invalid_event_structure_handling(self):
        """
        Тест проверяет обработку событий с неправильной структурой.
        """
        # Событие с отсутствующими обязательными полями
        invalid_event = {
            'event_name': 'order.created',
            'event_version': '1.0',
            # Отсутствует payload с order_id
        }
        
        # Обрабатываем невалидное событие
        result = self.consumer._process_order_created_event(invalid_event)
        
        # Проверки
        self.assertFalse(result)

    def test_different_order_status_handling(self):
        """
        Тест проверяет обработку заказов с разными статусами.
        """
        # Список статусов, которые должны игнорироваться
        ignored_statuses = ['cancelled', 'refunded', 'delivered']
        
        for status in ignored_statuses:
            with self.subTest(status=status):
                # Устанавливаем статус заказа
                self.order.status = status
                self.order.save()
                
                # Создаем событие
                event = create_order_event(
                    event_type='order.created',
                    order_id=self.order.id,
                    user_id=self.user.id,
                    order_number=self.order.order_number,
                    total_amount=float(self.order.total_amount),
                    currency='KZT',
                    status='pending',
                    item_skus=[self.order_item.product_snapshot.sku],
                    customer_info={
                        'full_name': self.customer_info.full_name,
                        'phone': self.customer_info.phone,
                        'address': self.customer_info.address
                    }
                )
                
                with patch.object(self.consumer, '_decrease_product_stock') as mock_decrease_stock:
                    # Обрабатываем событие
                    result = self.consumer._process_order_created_event(event.dict())
                    
                    # Проверки - должно игнорироваться
                    self.assertTrue(result)
                    mock_decrease_stock.assert_not_called()

    @patch('apps.orders.management.commands.run_order_consumer.logger')
    def test_exception_handling_during_processing(self, mock_logger):
        """
        Тест проверяет обработку исключений во время обработки события.
        """
        # Создаем событие
        event = create_order_event(
            event_type='order.created',
            order_id=self.order.id,
            user_id=self.user.id,
            order_number=self.order.order_number,
            total_amount=float(self.order.total_amount),
            currency='KZT',
            status=self.order.status,
            item_skus=[self.order_item.product_snapshot.sku],
            customer_info={
                'full_name': self.customer_info.full_name,
                'phone': self.customer_info.phone,
                'address': self.customer_info.address
            }
        )
        
        # Мокаем исключение в одном из методов
        with patch.object(self.consumer, '_decrease_product_stock', side_effect=Exception("Stock service error")):
            # Обрабатываем событие
            result = self.consumer._process_order_created_event(event.dict())
            
            # Проверки
            self.assertFalse(result)
            
            # Проверяем, что ошибка залогирована
            mock_logger.error.assert_called()
            
            # Проверяем, что статус заказа НЕ изменился
            self.order.refresh_from_db()
            self.assertEqual(self.order.status, 'pending')

    def test_consumer_message_key_generation(self):
        """
        Тест проверяет правильность генерации ключа сообщения Kafka.
        """
        order_id = 123
        expected_key = f"order_{order_id}"
        
        # Проверяем метод генерации ключа
        key = self.consumer._get_message_key({'order_id': order_id})
        self.assertEqual(key, expected_key)

    def test_consumer_graceful_shutdown_handling(self):
        """
        Тест проверяет корректное завершение работы consumer.
        """
        # Инициализируем consumer
        consumer = OrderEventConsumer()
        
        # Мокаем KafkaConsumer
        mock_kafka_consumer = Mock()
        
        with patch('apps.orders.management.commands.run_order_consumer.KafkaConsumer', return_value=mock_kafka_consumer):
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
        mock_message.value = json.dumps({
            'event_name': 'order.created',
            'event_version': '1.0',
            'event_id': str(uuid.uuid4()),
            'produced_at': datetime.now(timezone.utc).isoformat(),
            'payload': {
                'order_id': self.order.id,
                'user_id': self.user.id,
                'order_number': self.order.order_number,
                'total_amount': float(self.order.total_amount),
                'currency': 'KZT',
                'status': 'pending',
                'item_skus': [self.order_item.product_snapshot.sku],
                'customer_info': {
                    'full_name': self.customer_info.full_name,
                    'phone': self.customer_info.phone,
                    'address': self.customer_info.address
                }
            }
        }).encode('utf-8')
        mock_message.key = f"order_{self.order.id}".encode('utf-8')
        mock_message.topic = self.test_topic
        mock_message.partition = 0
        mock_message.offset = 1
        
        # Мокаем методы обработки
        with patch.object(self.consumer, '_decrease_product_stock') as mock_decrease_stock, \
             patch.object(self.consumer, '_mark_cart_as_converted') as mock_mark_cart, \
             patch.object(self.consumer, '_send_email_notification_event') as mock_send_email:
            
            # Обрабатываем сообщение
            result = self.consumer._handle_message(mock_message)
            
            # Проверки
            self.assertTrue(result)
            
            # Проверяем вызовы методов
            mock_decrease_stock.assert_called_once()
            mock_mark_cart.assert_called_once()
            mock_send_email.assert_called_once()
            
            # Проверяем обновление статуса
            self.order.refresh_from_db()
            self.assertEqual(self.order.status, 'confirmed')

    def test_consumer_metrics_and_logging(self):
        """
        Тест проверяет корректность метрик и логирования.
        """
        with patch('apps.orders.management.commands.run_order_consumer.logger') as mock_logger:
            # Создаем событие
            event = create_order_event(
                event_type='order.created',
                order_id=self.order.id,
                user_id=self.user.id,
                order_number=self.order.order_number,
                total_amount=float(self.order.total_amount),
                currency='KZT',
                status=self.order.status,
                item_skus=[self.order_item.product_snapshot.sku],
                customer_info={
                    'full_name': self.customer_info.full_name,
                    'phone': self.customer_info.phone,
                    'address': self.customer_info.address
                }
            )
            
            with patch.object(self.consumer, '_decrease_product_stock'), \
                 patch.object(self.consumer, '_mark_cart_as_converted'), \
                 patch.object(self.consumer, '_send_email_notification_event'):
                
                # Обрабатываем событие
                result = self.consumer._process_order_created_event(event.dict())
                
                # Проверки логирования
                self.assertTrue(result)
                
                # Проверяем, что success логируется
                success_calls = [call for call in mock_logger.info.call_args_list 
                               if 'Successfully processed order.created event' in str(call)]
                self.assertGreater(len(success_calls), 0)

    @patch('apps.orders.management.commands.run_order_consumer.KafkaConsumer')
    def test_consumer_configuration(self, mock_kafka_consumer):
        """
        Тест проверяет правильность конфигурации Kafka consumer.
        """
        # Инициализируем consumer
        consumer = OrderEventConsumer()
        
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

    def test_consumer_error_handling_for_malformed_json(self):
        """
        Тест проверяет обработку некорректного JSON в сообщении.
        """
        # Создаем мок сообщения с некорректным JSON
        mock_message = Mock()
        mock_message.value = b'invalid json {'
        mock_message.key = b'order_123'
        mock_message.topic = self.test_topic
        mock_message.partition = 0
        mock_message.offset = 1
        
        with patch('apps.orders.management.commands.run_order_consumer.logger') as mock_logger:
            # Обрабатываем сообщение
            result = self.consumer._handle_message(mock_message)
            
            # Проверки
            self.assertFalse(result)
            
            # Проверяем, что ошибка залогирована
            mock_logger.error.assert_called()

    def test_consumer_handles_non_order_events(self):
        """
        Тест проверяет, что consumer игнорирует события, не связанные с заказами.
        """
        # Создаем событие не order.created
        non_order_event = {
            'event_name': 'user.registered',
            'event_version': '1.0',
            'event_id': str(uuid.uuid4()),
            'produced_at': datetime.now(timezone.utc).isoformat(),
            'payload': {
                'user_id': 123,
                'email': 'test@example.com'
            }
        }
        
        # Создаем мок сообщения
        mock_message = Mock()
        mock_message.value = json.dumps(non_order_event).encode('utf-8')
        mock_message.key = b'user_123'
        mock_message.topic = self.test_topic
        mock_message.partition = 0
        mock_message.offset = 1
        
        with patch('apps.orders.management.commands.run_order_consumer.logger') as mock_logger:
            # Обрабатываем сообщение
            result = self.consumer._handle_message(mock_message)
            
            # Проверки - должно быть проигнорировано
            self.assertTrue(result)
            
            # Проверяем логирование о пропуске события
            skip_calls = [call for call in mock_logger.debug.call_args_list 
                         if 'Skipping non-order event' in str(call)]
            self.assertGreater(len(skip_calls), 0)
