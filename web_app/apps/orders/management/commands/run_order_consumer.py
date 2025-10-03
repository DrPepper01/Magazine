"""
Django management команда для запуска Kafka consumer для обработки событий заказов.
Обрабатывает событие order.created и выполняет пост-ордерные операции.
"""
import json
import logging
import signal
import sys
from typing import Dict, Any, List

from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import transaction
from kafka import KafkaConsumer
from kafka.errors import KafkaError

from apps.orders.domain.entities import OrderStatus
from apps.orders.interfaces import IOrderRepository
from apps.orders.repos.factory import get_order_repo
from apps.core.kafka import send_kafka_event
from apps.core.events import create_system_event, SystemEvent

logger = logging.getLogger(__name__)


class OrderEventConsumer:
    """
    Kafka consumer для обработки событий заказов.
    
    Обрабатывает order.created события и выполняет:
    - Уменьшение остатков товаров
    - Маркировку корзины как конвертированной
    - Отправку уведомлений
    """
    
    def __init__(self):
        self.consumer = None
        self.order_repo: IOrderRepository = get_order_repo()
        self.should_stop = False
        self._setup_signal_handlers()
    
    def _setup_signal_handlers(self):
        """Настройка обработчиков сигналов для graceful shutdown."""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Обработчик сигналов для завершения работы consumer."""
        logger.info(f"Received signal {signum}, stopping consumer...")
        self.should_stop = True
        if self.consumer:
            self.consumer.close()
    
    def start_consuming(self):
        """Запуск потребления сообщений из Kafka."""
        try:
            # Конфигурация consumer
            consumer_config = {
                'bootstrap_servers': settings.KAFKA_BOOTSTRAP_SERVERS,
                'group_id': 'order-processor-group',
                'auto_offset_reset': 'latest',  # Начинаем с новых сообщений
                'enable_auto_commit': False,  # Ручное подтверждение
                'value_deserializer': lambda x: json.loads(x.decode('utf-8')),
                'key_deserializer': lambda x: x.decode('utf-8') if x else None,
                'session_timeout_ms': 30000,
                'heartbeat_interval_ms': 10000,
                'max_poll_records': 10,  # Обрабатываем по 10 сообщений за раз
            }
            
            self.consumer = KafkaConsumer(
                settings.KAFKA_TOPICS['order_events'],
                **consumer_config
            )
            
            logger.info(
                f"Started order consumer, listening to topic: "
                f"{settings.KAFKA_TOPICS['order_events']}"
            )
            
            # Основной цикл потребления
            while not self.should_stop:
                try:
                    # Получаем пакет сообщений
                    message_batch = self.consumer.poll(timeout_ms=1000)
                    
                    if not message_batch:
                        continue
                    
                    # Обрабатываем сообщения
                    for topic_partition, messages in message_batch.items():
                        for message in messages:
                            try:
                                self._process_message(message)
                            except Exception as e:
                                logger.error(
                                    f"Error processing message from offset {message.offset}: {e}",
                                    exc_info=True
                                )
                                # Продолжаем обработку других сообщений
                                continue
                    
                    # Подтверждаем обработку всех сообщений в пакете
                    self.consumer.commit()
                    
                except Exception as e:
                    logger.error(f"Error in consumer loop: {e}", exc_info=True)
                    
        except KafkaError as e:
            logger.error(f"Kafka consumer error: {e}")
            raise
        finally:
            if self.consumer:
                self.consumer.close()
                logger.info("Order consumer stopped")
    
    def _process_message(self, message):
        """
        Обработка одного сообщения из Kafka.
        
        Args:
            message: Сообщение Kafka
        """
        try:
            event_data = message.value
            
            # Проверяем структуру сообщения
            if not self._validate_message_structure(event_data):
                logger.warning(f"Invalid message structure: {event_data}")
                return
            
            event_name = event_data.get('event_name')
            if event_name != 'order.created':
                logger.debug(f"Ignoring event: {event_name}")
                return
            
            # Извлекаем данные из payload
            payload = event_data.get('payload', {})
            order_id = payload.get('order_id')
            user_id = payload.get('user_id')
            item_skus = payload.get('item_skus', [])
            
            logger.info(
                f"Processing order.created event for order_id: {order_id}, "
                f"user_id: {user_id}, items: {len(item_skus)}"
            )
            
            # Проверяем идемпотентность
            if not self._is_processing_needed(order_id):
                logger.info(f"Order {order_id} already processed, skipping")
                return
            
            # Выполняем пост-ордерные операции в транзакции
            with transaction.atomic():
                self._process_order_created(order_id, user_id, item_skus, payload)
            
            logger.info(f"Successfully processed order.created event for order_id: {order_id}")
            
        except Exception as e:
            logger.error(
                f"Error processing order.created event: {e}",
                exc_info=True
            )
            raise
    
    def _validate_message_structure(self, event_data: Dict[str, Any]) -> bool:
        """Валидация структуры сообщения согласно ТЗ."""
        required_fields = ['event_id', 'event_name', 'event_version', 'produced_at', 'payload']
        
        for field in required_fields:
            if field not in event_data:
                return False
        
        payload = event_data.get('payload', {})
        required_payload_fields = ['order_id', 'user_id', 'total_amount', 'currency']
        
        for field in required_payload_fields:
            if field not in payload:
                return False
        
        return True
    
    def _is_processing_needed(self, order_id: int) -> bool:
        """
        Проверка идемпотентности - нужно ли обрабатывать событие.
        
        Args:
            order_id: ID заказа
            
        Returns:
            bool: True если обработка нужна, False если уже обработано
        """
        try:
            # Получаем заказ из БД
            order = self.order_repo.get_by_id(order_id)
            if not order:
                logger.warning(f"Order {order_id} not found in database")
                return False
            
            # Если заказ уже не в статусе PENDING, значит он уже обработан
            if order.status != OrderStatus.PENDING:
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking order {order_id} status: {e}")
            return False
    
    def _process_order_created(
        self, 
        order_id: int, 
        user_id: int, 
        item_skus: List[str], 
        payload: Dict[str, Any]
    ):
        """
        Выполнение пост-ордерных операций.
        
        Args:
            order_id: ID заказа
            user_id: ID пользователя
            item_skus: Список SKU товаров
            payload: Полные данные события
        """
        # 1. Уменьшаем остатки товаров
        self._decrease_product_stock(item_skus, order_id)
        
        # 2. Маркируем корзину как конвертированную
        self._mark_cart_as_converted(user_id, order_id)
        
        # 3. Отправляем уведомление по email
        self._send_email_notification(user_id, order_id, payload)
        
        # 4. Обновляем статус заказа на CONFIRMED
        self._update_order_status(order_id)
    
    def _decrease_product_stock(self, item_skus: List[str], order_id: int):
        """
        Уменьшение остатков товаров.
        
        Args:
            item_skus: Список SKU товаров
            order_id: ID заказа для логирования
        """
        try:
            # TODO: Здесь должен быть вызов ProductService.decrease_stock()
            # Пока логируем как заглушку
            for sku in item_skus:
                logger.info(f"Decreasing stock for SKU: {sku} (order: {order_id})")
                # ProductService.decrease_stock(sku, quantity)
                
        except Exception as e:
            logger.error(f"Error decreasing stock for order {order_id}: {e}")
            raise
    
    def _mark_cart_as_converted(self, user_id: int, order_id: int):
        """
        Маркировка корзины как конвертированной.
        
        Args:
            user_id: ID пользователя
            order_id: ID заказа для логирования
        """
        try:
            # TODO: Здесь должен быть вызов CartService.mark_as_converted()
            # Пока логируем как заглушку
            logger.info(f"Marking cart as converted for user: {user_id} (order: {order_id})")
            # CartService.mark_as_converted(user_id)
            
        except Exception as e:
            logger.error(f"Error marking cart as converted for order {order_id}: {e}")
            raise
    
    def _send_email_notification(self, user_id: int, order_id: int, payload: Dict[str, Any]):
        """
        Отправка уведомления по email.
        
        Args:
            user_id: ID пользователя
            order_id: ID заказа
            payload: Данные заказа
        """
        try:
            # Создаем событие для отправки уведомления
            notification_event = create_system_event(
                event_type='notification.send_email',
                service_name='order-processor',
                user_id=user_id,
                notification_type='order_confirmation',
                order_id=order_id,
                recipient_email=payload.get('customer_email'),
                template='order_created',
                order_data=payload
            )
            
            # Отправляем в топик уведомлений
            # TODO: Добавить топик для уведомлений в settings
            notification_topic = settings.KAFKA_TOPICS.get('system_events', 'calliope.system.events')
            success = send_kafka_event(
                topic=notification_topic,
                event=notification_event,
                key=f"notification_{user_id}",
                async_send=True
            )
            
            if success:
                logger.info(f"Email notification event sent for order {order_id}")
            else:
                logger.error(f"Failed to send email notification event for order {order_id}")
                
        except Exception as e:
            logger.error(f"Error sending email notification for order {order_id}: {e}")
            raise
    
    def _update_order_status(self, order_id: int):
        """
        Обновление статуса заказа на CONFIRMED.
        
        Args:
            order_id: ID заказа
        """
        try:
            # Получаем заказ
            order = self.order_repo.get_by_id(order_id)
            if not order:
                logger.error(f"Order {order_id} not found for status update")
                return
            
            # Обновляем статус
            order.status = OrderStatus.CONFIRMED
            self.order_repo.update(order)
            
            logger.info(f"Order {order_id} status updated to CONFIRMED")
            
        except Exception as e:
            logger.error(f"Error updating order {order_id} status: {e}")
            raise


class Command(BaseCommand):
    help = 'Запускает Kafka consumer для обработки событий заказов'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--log-level',
            choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
            default='INFO',
            help='Уровень логирования'
        )
    
    def handle(self, *args, **options):
        # Настройка логирования
        log_level = getattr(logging, options['log_level'])
        logging.getLogger('apps.orders').setLevel(log_level)
        
        self.stdout.write(
            self.style.SUCCESS('🚀 Запуск Order Event Consumer')
        )
        
        try:
            consumer = OrderEventConsumer()
            consumer.start_consuming()
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING('⚠️ Consumer остановлен пользователем')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Ошибка consumer: {e}')
            )
            sys.exit(1)
