"""
Unit-тесты для notification consumer.
Проверяют обработку событий уведомлений из Kafka.
"""
import json
import time
from unittest.mock import Mock, patch, MagicMock
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.notifications.management.commands.run_notification_consumer import NotificationEventConsumer

User = get_user_model()


class TestNotificationEventConsumer(TestCase):
    """Тесты для NotificationEventConsumer класса."""
    
    def setUp(self):
        """Настройка тестового окружения."""
        self.consumer = NotificationEventConsumer()
        
        # Создаем тестового пользователя
        self.test_user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        
    def _create_mock_kafka_message(self, event_data: dict):
        """
        Создает мок Kafka сообщения.
        
        Args:
            event_data: Данные события
            
        Returns:
            Mock: Мок объект Kafka сообщения
        """
        mock_message = Mock()
        mock_message.value = event_data
        mock_message.offset = 123
        return mock_message
        
    def _create_order_created_event(self, user_id: int, order_number: str, total_amount: str = "150.00"):
        """
        Создает событие order.created для тестирования.
        
        Args:
            user_id: ID пользователя
            order_number: Номер заказа
            total_amount: Сумма заказа
            
        Returns:
            dict: Данные события
        """
        return {
            'event_type': 'order.created',
            'timestamp': time.time(),
            'correlation_id': 'test-correlation-123',
            'metadata': {
                'user_id': user_id,
                'order_number': order_number,
                'total_amount': total_amount,
                'order_id': 1,
                'status': 'pending'
            }
        }
        
    def _create_user_registered_event(self, user_id: int, email: str, first_name: str = "NewUser"):
        """
        Создает событие user.registered для тестирования.
        
        Args:
            user_id: ID пользователя
            email: Email пользователя
            first_name: Имя пользователя
            
        Returns:
            dict: Данные события
        """
        return {
            'event_type': 'user.registered',
            'timestamp': time.time(),
            'correlation_id': 'test-correlation-456',
            'metadata': {
                'user_id': user_id,
                'email': email,
                'first_name': first_name,
                'registration_date': time.time()
            }
        }
        
    def _create_order_shipped_event(self, user_id: int, order_number: str, tracking_number: str = None):
        """
        Создает событие order.shipped для тестирования.
        
        Args:
            user_id: ID пользователя
            order_number: Номер заказа
            tracking_number: Трек-номер
            
        Returns:
            dict: Данные события
        """
        return {
            'event_type': 'order.shipped',
            'timestamp': time.time(),
            'correlation_id': 'test-correlation-789',
            'metadata': {
                'user_id': user_id,
                'order_number': order_number,
                'tracking_number': tracking_number,
                'order_id': 1,
                'shipping_date': time.time()
            }
        }
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_order_confirmation_email')
    def test_handle_order_created_success(self, mock_send_email):
        """
        Тест успешной обработки события order.created.
        Проверяет, что вызывается send_order_confirmation_email.
        """
        # Arrange
        mock_send_email.return_value = True
        event_data = self._create_order_created_event(
            user_id=self.test_user.id,
            order_number="ORD-001",
            total_amount="99.99"
        )
        
        # Act
        self.consumer._handle_order_created(event_data)
        
        # Assert
        mock_send_email.assert_called_once_with(
            user_email='test@example.com',
            order_number='ORD-001',
            order_total='99.99'
        )
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_order_confirmation_email')
    def test_handle_order_created_missing_data(self, mock_send_email):
        """
        Тест обработки события order.created с недостающими данными.
        """
        # Arrange
        event_data = {
            'event_type': 'order.created',
            'timestamp': time.time(),
            'metadata': {
                'user_id': self.test_user.id,
                # order_number отсутствует
                'total_amount': "99.99"
            }
        }
        
        # Act
        self.consumer._handle_order_created(event_data)
        
        # Assert
        mock_send_email.assert_not_called()
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_order_confirmation_email')
    def test_handle_order_created_user_not_found(self, mock_send_email):
        """
        Тест обработки события order.created для несуществующего пользователя.
        """
        # Arrange
        event_data = self._create_order_created_event(
            user_id=99999,  # Несуществующий пользователь
            order_number="ORD-001"
        )
        
        # Act
        self.consumer._handle_order_created(event_data)
        
        # Assert
        mock_send_email.assert_not_called()
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_welcome_email')
    def test_handle_user_registered_success(self, mock_send_email):
        """
        Тест успешной обработки события user.registered.
        Проверяет, что вызывается send_welcome_email.
        """
        # Arrange
        mock_send_email.return_value = True
        event_data = self._create_user_registered_event(
            user_id=self.test_user.id,
            email='newuser@example.com',
            first_name='John'
        )
        
        # Act
        self.consumer._handle_user_registered(event_data)
        
        # Assert
        mock_send_email.assert_called_once_with(
            user_email='newuser@example.com',
            user_name='John'
        )
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_welcome_email')
    def test_handle_user_registered_missing_email(self, mock_send_email):
        """
        Тест обработки события user.registered без email.
        """
        # Arrange
        event_data = {
            'event_type': 'user.registered',
            'timestamp': time.time(),
            'metadata': {
                'user_id': self.test_user.id,
                # email отсутствует
                'first_name': 'John'
            }
        }
        
        # Act
        self.consumer._handle_user_registered(event_data)
        
        # Assert
        mock_send_email.assert_not_called()
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_order_shipped_email')
    def test_handle_order_shipped_success(self, mock_send_email):
        """
        Тест успешной обработки события order.shipped.
        Проверяет, что вызывается send_order_shipped_email.
        """
        # Arrange
        mock_send_email.return_value = True
        event_data = self._create_order_shipped_event(
            user_id=self.test_user.id,
            order_number="ORD-002",
            tracking_number="TRACK123456"
        )
        
        # Act
        self.consumer._handle_order_shipped(event_data)
        
        # Assert
        mock_send_email.assert_called_once_with(
            user_email='test@example.com',
            order_number='ORD-002',
            tracking_number='TRACK123456'
        )
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_order_shipped_email')
    def test_handle_order_shipped_no_tracking(self, mock_send_email):
        """
        Тест обработки события order.shipped без трек-номера.
        """
        # Arrange
        mock_send_email.return_value = True
        event_data = self._create_order_shipped_event(
            user_id=self.test_user.id,
            order_number="ORD-003",
            tracking_number=None
        )
        
        # Act
        self.consumer._handle_order_shipped(event_data)
        
        # Assert
        mock_send_email.assert_called_once_with(
            user_email='test@example.com',
            order_number='ORD-003',
            tracking_number=None
        )
        
    def test_validate_event_structure_valid(self):
        """
        Тест валидации корректной структуры события.
        """
        # Arrange
        event_data = {
            'event_type': 'order.created',
            'timestamp': time.time(),
            'metadata': {'key': 'value'}
        }
        
        # Act
        result = self.consumer._validate_event_structure(event_data)
        
        # Assert
        self.assertTrue(result)
        
    def test_validate_event_structure_invalid(self):
        """
        Тест валидации некорректной структуры события.
        """
        # Arrange
        event_data = {
            'event_type': 'order.created',
            # timestamp и metadata отсутствуют
        }
        
        # Act
        result = self.consumer._validate_event_structure(event_data)
        
        # Assert
        self.assertFalse(result)
        
    def test_get_user_email_existing_user(self):
        """
        Тест получения email существующего пользователя.
        """
        # Act
        result = self.consumer._get_user_email(self.test_user.id)
        
        # Assert
        self.assertEqual(result, 'test@example.com')
        
    def test_get_user_email_nonexistent_user(self):
        """
        Тест получения email несуществующего пользователя.
        """
        # Act
        result = self.consumer._get_user_email(99999)
        
        # Assert
        self.assertIsNone(result)
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_order_confirmation_email')
    def test_handle_message_order_created(self, mock_send_email):
        """
        Тест полной обработки сообщения order.created.
        """
        # Arrange
        mock_send_email.return_value = True
        event_data = self._create_order_created_event(
            user_id=self.test_user.id,
            order_number="ORD-FULL-001"
        )
        mock_message = self._create_mock_kafka_message(event_data)
        
        # Act
        self.consumer._handle_message('calliope.order.events', mock_message)
        
        # Assert
        mock_send_email.assert_called_once()
        self.assertEqual(self.consumer.processed_count, 1)
        
    def test_handle_message_unknown_event_type(self):
        """
        Тест обработки сообщения с неизвестным типом события.
        """
        # Arrange
        event_data = {
            'event_type': 'unknown.event',
            'timestamp': time.time(),
            'metadata': {'key': 'value'}
        }
        mock_message = self._create_mock_kafka_message(event_data)
        
        # Act
        self.consumer._handle_message('calliope.order.events', mock_message)
        
        # Assert
        # Событие должно быть пропущено без ошибок
        self.assertEqual(self.consumer.processed_count, 0)
        self.assertEqual(self.consumer.error_count, 0)
        
    def test_handle_message_invalid_json(self):
        """
        Тест обработки сообщения с некорректным JSON.
        """
        # Arrange
        mock_message = Mock()
        mock_message.value = "invalid-json"  # Некорректный JSON
        mock_message.offset = 123
        
        # Act
        self.consumer._handle_message('calliope.order.events', mock_message)
        
        # Assert
        self.assertEqual(self.consumer.error_count, 1)
        
    def test_handle_message_invalid_structure(self):
        """
        Тест обработки сообщения с некорректной структурой события.
        """
        # Arrange
        event_data = {
            'invalid': 'structure',
            # Отсутствуют обязательные поля
        }
        mock_message = self._create_mock_kafka_message(event_data)
        
        # Act
        self.consumer._handle_message('calliope.order.events', mock_message)
        
        # Assert
        # Сообщение должно быть пропущено из-за некорректной структуры
        self.assertEqual(self.consumer.processed_count, 0)
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_order_confirmation_email')
    @patch('apps.notifications.management.commands.run_notification_consumer.send_welcome_email')
    def test_event_handlers_mapping(self, mock_welcome_email, mock_order_email):
        """
        Тест маппинга обработчиков событий.
        """
        # Arrange
        mock_order_email.return_value = True
        mock_welcome_email.return_value = True
        
        # Проверяем наличие всех обязательных обработчиков
        expected_handlers = {
            'order.created',
            'user.registered',
            'order.shipped'
        }
        
        # Act & Assert
        actual_handlers = set(self.consumer.event_handlers.keys())
        self.assertEqual(expected_handlers, actual_handlers)
        
        # Проверяем, что обработчики являются callable
        for handler in self.consumer.event_handlers.values():
            self.assertTrue(callable(handler))


class TestNotificationConsumerIntegration(TestCase):
    """Интеграционные тесты для notification consumer."""
    
    def setUp(self):
        """Настройка тестового окружения."""
        self.consumer = NotificationEventConsumer()
        
        # Создаем тестового пользователя
        self.test_user = User.objects.create_user(
            email='integration@example.com',
            password='testpass123',
            first_name='Integration',
            last_name='Test'
        )
        
    @patch('apps.notifications.management.commands.run_notification_consumer.send_order_confirmation_email')
    @patch('apps.notifications.management.commands.run_notification_consumer.send_welcome_email')
    @patch('apps.notifications.management.commands.run_notification_consumer.send_order_shipped_email')
    def test_multiple_events_processing(self, mock_shipped_email, mock_welcome_email, mock_order_email):
        """
        Интеграционный тест обработки нескольких типов событий.
        """
        # Arrange
        mock_order_email.return_value = True
        mock_welcome_email.return_value = True
        mock_shipped_email.return_value = True
        
        # Создаем события разных типов
        events = [
            {
                'event_type': 'order.created',
                'timestamp': time.time(),
                'metadata': {
                    'user_id': self.test_user.id,
                    'order_number': 'ORD-INT-001',
                    'total_amount': '75.00'
                }
            },
            {
                'event_type': 'user.registered',
                'timestamp': time.time(),
                'metadata': {
                    'user_id': self.test_user.id,
                    'email': 'newuser@integration.com',
                    'first_name': 'NewUser'
                }
            },
            {
                'event_type': 'order.shipped',
                'timestamp': time.time(),
                'metadata': {
                    'user_id': self.test_user.id,
                    'order_number': 'ORD-INT-002',
                    'tracking_number': 'TRACK-INT-123'
                }
            }
        ]
        
        # Act
        for event_data in events:
            mock_message = Mock()
            mock_message.value = event_data
            mock_message.offset = 123
            
            self.consumer._handle_message('calliope.order.events', mock_message)
        
        # Assert
        # Проверяем, что все события обработаны
        self.assertEqual(self.consumer.processed_count, 3)
        self.assertEqual(self.consumer.error_count, 0)
        
        # Проверяем, что каждый обработчик был вызван
        mock_order_email.assert_called_once()
        mock_welcome_email.assert_called_once()
        mock_shipped_email.assert_called_once()
        
    def test_consumer_initialization(self):
        """
        Тест корректной инициализации consumer.
        """
        # Assert
        self.assertIsNotNone(self.consumer.topics)
        self.assertIsNotNone(self.consumer.event_handlers)
        self.assertEqual(self.consumer.processed_count, 0)
        self.assertEqual(self.consumer.error_count, 0)
        self.assertFalse(self.consumer._shutdown_event.is_set())
        
        # Проверяем топики
        expected_topics = [
            'calliope.order.events',
            'calliope.user.events'
        ]
        self.assertEqual(self.consumer.topics, expected_topics)
