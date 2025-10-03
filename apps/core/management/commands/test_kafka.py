"""
Django management command для тестирования Kafka интеграции.
Отправляет тестовые события и проверяет работу продюсера.
"""
import time
import uuid
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from apps.core.kafka import kafka_producer, send_kafka_event
from apps.core.events import (
    create_user_event, create_cart_event, create_order_event,
    create_catalog_event, create_system_event,
    UserEvent, CartEvent, OrderEvent, CatalogEvent, SystemEvent
)


class Command(BaseCommand):
    help = 'Тестирует Kafka интеграцию, отправляя различные типы событий'

    def add_arguments(self, parser):
        parser.add_argument(
            '--event-type',
            choices=['user', 'cart', 'order', 'catalog', 'system', 'all'],
            default='all',
            help='Тип события для тестирования'
        )
        parser.add_argument(
            '--count',
            type=int,
            default=1,
            help='Количество событий для отправки'
        )
        parser.add_argument(
            '--async',
            action='store_true',
            help='Использовать асинхронную отправку'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Начало тестирования Kafka интеграции'))
        
        # Проверяем подключение к Kafka
        if not kafka_producer.is_connected:
            self.stdout.write(self.style.ERROR('Kafka продюсер не подключен'))
            return
        
        self.stdout.write(self.style.SUCCESS('Kafka продюсер подключен'))
        
        event_type = options['event_type']
        count = options['count']
        use_async = options['async']
        
        correlation_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())
        
        self.stdout.write(
            f'📊 Параметры тестирования:\n'
            f'   - Тип события: {event_type}\n'
            f'   - Количество: {count}\n'
            f'   - Асинхронная отправка: {use_async}\n'
            f'   - Correlation ID: {correlation_id}\n'
            f'   - Session ID: {session_id}'
        )
        
        success_count = 0
        total_count = 0
        
        for i in range(count):
            if event_type in ['user', 'all']:
                success_count += self._test_user_events(correlation_id, session_id, use_async)
                total_count += 1
                
            if event_type in ['cart', 'all']:
                success_count += self._test_cart_events(correlation_id, session_id, use_async)
                total_count += 1
                
            if event_type in ['order', 'all']:
                success_count += self._test_order_events(correlation_id, session_id, use_async)
                total_count += 1
                
            if event_type in ['catalog', 'all']:
                success_count += self._test_catalog_events(correlation_id, session_id, use_async)
                total_count += 1
                
            if event_type in ['system', 'all']:
                success_count += self._test_system_events(correlation_id, session_id, use_async)
                total_count += 1
        
        # Форсируем отправку всех буферизованных сообщений
        kafka_producer.flush(timeout=10)
        
        self.stdout.write(
            self.style.SUCCESS(
                f'✅ Тестирование завершено!\n'
                f'   Успешно отправлено: {success_count}/{total_count} событий'
            )
        )

    def _test_user_events(self, correlation_id: str, session_id: str, use_async: bool) -> int:
        """Тестирует события пользователей."""
        self.stdout.write('👤 Тестирование пользовательских событий...')
        
        event = create_user_event(
            event_type=UserEvent.EventTypes.USER_REGISTERED,
            user_id=12345,
            email='test@example.com',
            first_name='Test',
            last_name='User',
            correlation_id=correlation_id,
            session_id=session_id,
            registration_method='email',
            source='web'
        )
        
        topic = settings.KAFKA_TOPICS['user_events']
        success = send_kafka_event(topic, event, key=f"user_{event.user_id}", async_send=use_async)
        
        if success:
            self.stdout.write(
                self.style.SUCCESS(f'Отправлено событие: {event.event_type} в топик {topic}')
            )
            return 1
        else:
            self.stdout.write(
                self.style.ERROR(f'Ошибка отправки события: {event.event_type}')
            )
            return 0

    def _test_cart_events(self, correlation_id: str, session_id: str, use_async: bool) -> int:
        """Тестирует события корзины."""
        self.stdout.write('🛒 Тестирование событий корзины...')
        
        event = create_cart_event(
            event_type=CartEvent.EventTypes.ITEM_ADDED,
            cart_id=67890,
            user_id=12345,
            product_id=555,
            quantity=2,
            price=29.99,
            correlation_id=correlation_id,
            session_id=session_id,
            product_name='Test Product',
            category='Electronics'
        )
        
        topic = settings.KAFKA_TOPICS['cart_events']
        success = send_kafka_event(topic, event, key=f"cart_{event.metadata['cart_id']}", async_send=use_async)
        
        if success:
            self.stdout.write(
                self.style.SUCCESS(f'Отправлено событие: {event.event_type} в топик {topic}')
            )
            return 1
        else:
            self.stdout.write(
                self.style.ERROR(f'Ошибка отправки события: {event.event_type}')
            )
            return 0

    def _test_order_events(self, correlation_id: str, session_id: str, use_async: bool) -> int:
        """Тестирует события заказов."""
        self.stdout.write('📦 Тестирование событий заказов...')
        
        event = create_order_event(
            event_type=OrderEvent.EventTypes.ORDER_CREATED,
            order_id=11111,
            user_id=12345,
            total_amount=99.99,
            status='pending',
            payment_method='credit_card',
            delivery_address='123 Test Street, Test City',
            correlation_id=correlation_id,
            session_id=session_id,
            items_count=3,
            currency='USD'
        )
        
        topic = settings.KAFKA_TOPICS['order_events']
        success = send_kafka_event(topic, event, key=f"order_{event.metadata['order_id']}", async_send=use_async)
        
        if success:
            self.stdout.write(
                self.style.SUCCESS(f'Отправлено событие: {event.event_type} в топик {topic}')
            )
            return 1
        else:
            self.stdout.write(
                self.style.ERROR(f'Ошибка отправки события: {event.event_type}')
            )
            return 0

    def _test_catalog_events(self, correlation_id: str, session_id: str, use_async: bool) -> int:
        """Тестирует события каталога."""
        self.stdout.write('📚 Тестирование событий каталога...')
        
        event = create_catalog_event(
            event_type=CatalogEvent.EventTypes.PRODUCT_VIEWED,
            product_id=555,
            user_id=12345,
            product_name='Test Product',
            price=29.99,
            correlation_id=correlation_id,
            session_id=session_id,
            category='Electronics',
            brand='TestBrand',
            view_duration=15.5
        )
        
        topic = settings.KAFKA_TOPICS['catalog_events']
        success = send_kafka_event(topic, event, key=f"product_{event.metadata['product_id']}", async_send=use_async)
        
        if success:
            self.stdout.write(
                self.style.SUCCESS(f'Отправлено событие: {event.event_type} в топик {topic}')
            )
            return 1
        else:
            self.stdout.write(
                self.style.ERROR(f'Ошибка отправки события: {event.event_type}')
            )
            return 0

    def _test_system_events(self, correlation_id: str, session_id: str, use_async: bool) -> int:
        """Тестирует системные события."""
        self.stdout.write('⚙️ Тестирование системных событий...')
        
        event = create_system_event(
            event_type=SystemEvent.EventTypes.API_REQUEST,
            service_name='calliope-api',
            endpoint='/api/cart/items/',
            method='POST',
            status_code=201,
            response_time=142.5,
            correlation_id=correlation_id,
            session_id=session_id,
            user_agent='TestClient/1.0',
            ip_address='127.0.0.1'
        )
        
        topic = settings.KAFKA_TOPICS['system_events']
        success = send_kafka_event(topic, event, key='system', async_send=use_async)
        
        if success:
            self.stdout.write(
                self.style.SUCCESS(f'Отправлено событие: {event.event_type} в топик {topic}')
            )
            return 1
        else:
            self.stdout.write(
                self.style.ERROR(f'Ошибка отправки события: {event.event_type}')
            )
            return 0
