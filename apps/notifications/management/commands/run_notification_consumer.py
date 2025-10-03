"""
Management команда для запуска Kafka consumer уведомлений.
Обрабатывает события из топиков order_events и user_events.
"""
import json
import signal
import threading
import time
import logging
from typing import Dict, Any, Optional, Callable
from kafka import KafkaConsumer
from kafka.errors import KafkaError
from django.core.management.base import BaseCommand
from django.conf import settings
from django.contrib.auth import get_user_model

from apps.notifications.services import (
    send_order_confirmation_email,
    send_welcome_email,
    send_order_shipped_email
)

User = get_user_model()
logger = logging.getLogger(__name__)


class NotificationEventConsumer:
    """
    Консьюмер событий уведомлений из Kafka.
    Обрабатывает события из топиков order_events и user_events.
    """
    
    def __init__(self):
        self._shutdown_event = threading.Event()
        self._consumer = None
        
        # Настройка топиков для подписки
        self.topics = [
            getattr(settings, 'KAFKA_TOPIC_ORDER_EVENTS', 'calliope.order.events'),
            getattr(settings, 'KAFKA_TOPIC_USER_EVENTS', 'calliope.user.events'),
        ]
        
        # Маппинг типов событий на обработчики
        self.event_handlers: Dict[str, Callable] = {
            'order.created': self._handle_order_created,
            'user.registered': self._handle_user_registered,
            'order.shipped': self._handle_order_shipped,
        }
        
        # Счетчики для мониторинга
        self.processed_count = 0
        self.error_count = 0
        
    def _setup_signal_handlers(self):
        """Настраивает обработчики сигналов для graceful shutdown."""
        def signal_handler(signum, frame):
            logger.info(f"Получен сигнал {signum}. Начинаю graceful shutdown...")
            self.shutdown()
            
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
    def _get_kafka_config(self) -> Dict[str, Any]:
        """Возвращает конфигурацию Kafka consumer."""
        return {
            'bootstrap_servers': getattr(settings, 'KAFKA_BOOTSTRAP_SERVERS', ['localhost:9092']),
            'group_id': 'notification_service_group',
            'auto_offset_reset': 'latest',
            'enable_auto_commit': False,  # Используем manual commit
            'value_deserializer': lambda m: json.loads(m.decode('utf-8')),
            'consumer_timeout_ms': 1000,
            'session_timeout_ms': 30000,
            'heartbeat_interval_ms': 10000,
            'max_poll_records': 10,  # Обрабатываем небольшими порциями
        }
        
    def run_consumer(self):
        """Запускает основной цикл консьюмера."""
        self._setup_signal_handlers()
        
        logger.info("🚀 Запускаем Notification Consumer...")
        logger.info(f"📨 Подписываемся на топики: {', '.join(self.topics)}")
        
        kafka_config = self._get_kafka_config()
        
        try:
            self._consumer = KafkaConsumer(*self.topics, **kafka_config)
            logger.info(f"✅ Kafka consumer подключен к {kafka_config['bootstrap_servers']}")
            
            # Основной цикл обработки сообщений
            while not self._shutdown_event.is_set():
                try:
                    # Получаем сообщения с таймаутом
                    messages = self._consumer.poll(timeout_ms=1000)
                    
                    if not messages:
                        continue
                        
                    for topic_partition, records in messages.items():
                        for message in records:
                            if self._shutdown_event.is_set():
                                break
                                
                            self._handle_message(topic_partition.topic, message)
                            
                    # Подтверждаем обработку сообщений
                    self._consumer.commit()
                    
                except KafkaError as e:
                    logger.error(f"❌ Kafka error: {e}")
                    self.error_count += 1
                    time.sleep(5)  # Пауза перед повтором
                    
                except Exception as e:
                    logger.error(f"❌ Unexpected error in consumer loop: {e}")
                    self.error_count += 1
                    time.sleep(5)
                    
        except Exception as e:
            logger.error(f"❌ Failed to start consumer: {e}")
            
        finally:
            self._cleanup()
            
    def _handle_message(self, topic: str, message):
        """
        Обрабатывает отдельное сообщение из Kafka.
        
        Args:
            topic: Название топика
            message: Kafka сообщение
        """
        try:
            event_data = message.value
            event_type = event_data.get('event_type')
            
            logger.info(
                f"📨 Получено событие: {event_type} из топика {topic} "
                f"(offset: {message.offset})"
            )
            
            # Валидация структуры события
            if not self._validate_event_structure(event_data):
                logger.warning(f"⚠️ Некорректная структура события: {event_data}")
                return
                
            # Поиск и вызов обработчика события
            handler = self.event_handlers.get(event_type)
            if handler:
                handler(event_data)
                self.processed_count += 1
                logger.info(f"✅ Событие {event_type} обработано успешно")
            else:
                logger.info(f"ℹ️ Обработчик для события {event_type} не найден, пропускаем")
                
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON decode error: {e}")
            self.error_count += 1
            
        except Exception as e:
            logger.error(f"❌ Error handling message: {e}")
            self.error_count += 1
            
    def _validate_event_structure(self, event_data: Dict[str, Any]) -> bool:
        """
        Валидирует базовую структуру события.
        
        Args:
            event_data: Данные события
            
        Returns:
            bool: True если структура корректна
        """
        required_fields = ['event_type', 'timestamp', 'metadata']
        return all(field in event_data for field in required_fields)
        
    def _handle_order_created(self, event_data: Dict[str, Any]):
        """
        Обрабатывает событие создания заказа.
        Отправляет email подтверждения заказа.
        
        Args:
            event_data: Данные события заказа
        """
        try:
            metadata = event_data.get('metadata', {})
            user_id = metadata.get('user_id')
            order_number = metadata.get('order_number')
            order_total = metadata.get('total_amount', '0.00')
            
            if not user_id or not order_number:
                logger.warning(f"⚠️ Недостаточно данных для order.created: {metadata}")
                return
                
            # Получаем email пользователя
            user_email = self._get_user_email(user_id)
            if not user_email:
                logger.warning(f"⚠️ Email пользователя {user_id} не найден")
                return
                
            # Отправляем email подтверждения заказа
            success = send_order_confirmation_email(
                user_email=user_email,
                order_number=order_number,
                order_total=str(order_total)
            )
            
            if success:
                logger.info(f"📧 Email подтверждения заказа #{order_number} отправлен на {user_email}")
            else:
                logger.error(f"❌ Не удалось отправить email подтверждения заказа #{order_number}")
                
        except Exception as e:
            logger.error(f"❌ Error in _handle_order_created: {e}")
            
    def _handle_user_registered(self, event_data: Dict[str, Any]):
        """
        Обрабатывает событие регистрации пользователя.
        Отправляет приветственное email.
        
        Args:
            event_data: Данные события пользователя
        """
        try:
            metadata = event_data.get('metadata', {})
            user_id = metadata.get('user_id')
            email = metadata.get('email')
            first_name = metadata.get('first_name', 'Пользователь')
            
            if not user_id or not email:
                logger.warning(f"⚠️ Недостаточно данных для user.registered: {metadata}")
                return
                
            # Отправляем приветственное email
            success = send_welcome_email(
                user_email=email,
                user_name=first_name
            )
            
            if success:
                logger.info(f"📧 Приветственное письмо отправлено новому пользователю {email}")
            else:
                logger.error(f"❌ Не удалось отправить приветственное письмо пользователю {email}")
                
        except Exception as e:
            logger.error(f"❌ Error in _handle_user_registered: {e}")
            
    def _handle_order_shipped(self, event_data: Dict[str, Any]):
        """
        Обрабатывает событие отправки заказа.
        Отправляет email уведомления о доставке.
        
        Args:
            event_data: Данные события заказа
        """
        try:
            metadata = event_data.get('metadata', {})
            user_id = metadata.get('user_id')
            order_number = metadata.get('order_number')
            tracking_number = metadata.get('tracking_number')
            
            if not user_id or not order_number:
                logger.warning(f"⚠️ Недостаточно данных для order.shipped: {metadata}")
                return
                
            # Получаем email пользователя
            user_email = self._get_user_email(user_id)
            if not user_email:
                logger.warning(f"⚠️ Email пользователя {user_id} не найден")
                return
                
            # Отправляем email уведомления о доставке
            success = send_order_shipped_email(
                user_email=user_email,
                order_number=order_number,
                tracking_number=tracking_number
            )
            
            if success:
                logger.info(f"📧 Email уведомления о доставке заказа #{order_number} отправлен на {user_email}")
            else:
                logger.error(f"❌ Не удалось отправить email уведомления о доставке заказа #{order_number}")
                
        except Exception as e:
            logger.error(f"❌ Error in _handle_order_shipped: {e}")
            
    def _get_user_email(self, user_id: int) -> Optional[str]:
        """
        Получает email пользователя по его ID.
        
        Args:
            user_id: ID пользователя
            
        Returns:
            str: Email пользователя или None если не найден
        """
        try:
            user = User.objects.get(id=user_id)
            return user.email
        except User.DoesNotExist:
            logger.warning(f"⚠️ Пользователь с ID {user_id} не найден")
            return None
        except Exception as e:
            logger.error(f"❌ Error getting user email: {e}")
            return None
            
    def shutdown(self):
        """Инициирует graceful shutdown консьюмера."""
        logger.info("🛑 Инициирую shutdown консьюмера...")
        self._shutdown_event.set()
        
    def _cleanup(self):
        """Освобождает ресурсы консьюмера."""
        if self._consumer:
            try:
                self._consumer.close()
                logger.info("✅ Kafka consumer закрыт")
            except Exception as e:
                logger.error(f"❌ Error closing consumer: {e}")
                
        logger.info(
            f"📊 Статистика: обработано {self.processed_count} событий, "
            f"ошибок: {self.error_count}"
        )
        logger.info("👋 Notification Consumer остановлен")


class Command(BaseCommand):
    """Django management команда для запуска Kafka consumer уведомлений."""
    
    help = 'Запускает Kafka consumer для обработки событий уведомлений'
    
    def add_arguments(self, parser):
        """Добавляет аргументы командной строки."""
        parser.add_argument(
            '--log-level',
            type=str,
            default='INFO',
            choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
            help='Уровень логирования'
        )
        
    def handle(self, *args, **options):
        """Основной метод выполнения команды."""
        # Настройка логирования
        log_level = getattr(logging, options['log_level'])
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        self.stdout.write(
            self.style.SUCCESS(
                '🚀 Запускаем Notification Consumer для обработки событий уведомлений...'
            )
        )
        
        # Проверка настроек Kafka
        kafka_servers = getattr(settings, 'KAFKA_BOOTSTRAP_SERVERS', None)
        if not kafka_servers:
            self.stdout.write(
                self.style.ERROR(
                    '❌ KAFKA_BOOTSTRAP_SERVERS не настроен в settings!'
                )
            )
            return
            
        self.stdout.write(f"🔗 Подключение к Kafka: {kafka_servers}")
        
        try:
            # Создаем и запускаем консьюмер
            consumer = NotificationEventConsumer()
            consumer.run_consumer()
            
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING('⚡ Получен сигнал прерывания')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Критическая ошибка: {e}')
            )
        finally:
            self.stdout.write(
                self.style.SUCCESS('👋 Notification Consumer завершен')
            )
