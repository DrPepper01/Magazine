"""
Django management команда для запуска Kafka consumer для каталога товаров.
Обрабатывает события product.stock_changed согласно ТЗ.
"""
import json
import logging
import signal
import threading
from typing import Dict, Any

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from kafka import KafkaConsumer
from kafka.errors import KafkaError

logger = logging.getLogger(__name__)


class ProductEventConsumer:
    """
    Kafka consumer для обработки событий каталога товаров.
    
    Согласно ТЗ:
    - Слушает топик product_events  
    - Обрабатывает события product.stock_changed
    - Проверяет условие "снова в наличии" (old_stock == 0 и new_stock > 0)
    - Логирует уведомления для подписчиков
    """

    def __init__(self):
        self._shutdown_event = threading.Event()
        self._setup_signal_handlers()

    def _setup_signal_handlers(self):
        """Настройка обработчиков сигналов для graceful shutdown."""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}. Initiating graceful shutdown...")
            self._shutdown_event.set()

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    def run_consumer(self):
        """Основной цикл consumer."""
        # Конфигурация Kafka consumer
        kafka_config = {
            'bootstrap_servers': getattr(settings, 'KAFKA_BOOTSTRAP_SERVERS', ['kafka:9092']),
            'group_id': 'calliope_catalog_consumer_group',
            'auto_offset_reset': 'earliest',
            'enable_auto_commit': False,
            'value_deserializer': lambda m: json.loads(m.decode('utf-8')),
            'key_deserializer': lambda m: m.decode('utf-8') if m else None,
            'session_timeout_ms': 30000,
            'heartbeat_interval_ms': 10000,
            'max_poll_records': 10,
            'max_poll_interval_ms': 300000,
        }

        # Топик для событий каталога
        topic = getattr(settings, 'KAFKA_TOPICS', {}).get('product_events', 'calliope.product.events')
        
        logger.info(f"Starting catalog consumer for topic: {topic}")
        logger.info(f"Consumer group: {kafka_config['group_id']}")

        consumer = None
        try:
            consumer = KafkaConsumer(topic, **kafka_config)
            logger.info("Catalog consumer started successfully")

            # Основной цикл обработки сообщений
            while not self._shutdown_event.is_set():
                try:
                    # Получаем сообщения с таймаутом
                    messages = consumer.poll(timeout_ms=1000)
                    
                    if not messages:
                        continue

                    for topic_partition, records in messages.items():
                        for message in records:
                            try:
                                # Обрабатываем сообщение
                                success = self._handle_message(message)
                                
                                if success:
                                    # Коммитим offset только при успешной обработке
                                    consumer.commit_async()
                                else:
                                    logger.warning(f"Failed to process message at offset {message.offset}")

                            except Exception as e:
                                logger.error(f"Error processing message: {str(e)}")
                                continue

                except KafkaError as e:
                    logger.error(f"Kafka error: {str(e)}")
                    break
                except Exception as e:
                    logger.error(f"Unexpected error: {str(e)}")
                    continue

        except Exception as e:
            logger.error(f"Failed to start catalog consumer: {str(e)}")
            raise
        finally:
            if consumer:
                logger.info("Closing catalog consumer...")
                consumer.close()
                logger.info("Catalog consumer closed")

    def _handle_message(self, message) -> bool:
        """
        Обрабатывает отдельное Kafka сообщение.
        
        Args:
            message: Kafka сообщение
            
        Returns:
            bool: True если обработка успешна, False при ошибке
        """
        try:
            # Логируем информацию о сообщении
            logger.debug(
                f"Processing message: topic={message.topic}, "
                f"partition={message.partition}, offset={message.offset}, "
                f"key={message.key}"
            )

            # Парсим JSON
            event_data = message.value
            
            # Проверяем структуру события
            if not isinstance(event_data, dict):
                logger.warning(f"Invalid event structure: {type(event_data)}")
                return False

            # Получаем тип события
            event_name = event_data.get('event_name')
            if not event_name:
                logger.warning("Missing event_name in message")
                return False

            # Обрабатываем только события product.stock_changed
            if event_name == 'product.stock_changed':
                return self._process_stock_changed_event(event_data)
            else:
                # Игнорируем другие события
                logger.debug(f"Skipping non-stock event: {event_name}")
                return True

        except json.JSONDecodeError as e:
            logger.error(f"Failed to decode JSON message: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error handling message: {str(e)}")
            return False

    def _process_stock_changed_event(self, event_data: Dict[str, Any]) -> bool:
        """
        Обрабатывает событие product.stock_changed согласно ТЗ.
        
        Логика:
        - Проверяет, если old_stock == 0 и new_stock > 0
        - Если да, логирует сообщение "Товар [SKU] снова в наличии. Пора уведомить подписчиков!"
        
        Args:
            event_data: Данные события
            
        Returns:
            bool: True если обработка успешна
        """
        try:
            # Извлекаем payload
            payload = event_data.get('payload', {})
            if not payload:
                logger.warning("Missing payload in stock_changed event")
                return False

            # Извлекаем необходимые поля
            product_id = payload.get('product_id')
            sku = payload.get('sku')
            old_stock = payload.get('old_stock')
            new_stock = payload.get('new_stock')

            # Валидация обязательных полей
            if any(field is None for field in [product_id, sku, old_stock, new_stock]):
                logger.warning(
                    f"Missing required fields in stock_changed event: "
                    f"product_id={product_id}, sku={sku}, "
                    f"old_stock={old_stock}, new_stock={new_stock}"
                )
                return False

            # Логируем информацию о событии
            logger.info(
                f"Processing stock change: product_id={product_id}, "
                f"sku={sku}, old_stock={old_stock}, new_stock={new_stock}"
            )

            # Проверяем условие "снова в наличии" согласно ТЗ
            if old_stock == 0 and new_stock > 0:
                # Логируем сообщение согласно ТЗ
                logger.info(f"Товар {sku} снова в наличии. Пора уведомить подписчиков!")
                
                # В будущем здесь будет вызов сервиса уведомлений
                self._notify_product_available(product_id, sku, new_stock)
            else:
                # Логируем обычное изменение остатков
                logger.debug(
                    f"Stock change processed: {sku} stock changed from "
                    f"{old_stock} to {new_stock} (not back in stock)"
                )

            return True

        except Exception as e:
            logger.error(f"Error processing stock_changed event: {str(e)}")
            return False

    def _notify_product_available(self, product_id: int, sku: str, new_stock: int) -> None:
        """
        Placeholder для уведомления о появлении товара в наличии.
        
        В будущем здесь будет:
        - Поиск подписчиков на уведомления о товаре
        - Отправка email/SMS уведомлений
        - Создание push-уведомлений
        - Обновление статистики
        
        Args:
            product_id: ID товара
            sku: SKU товара  
            new_stock: Новый остаток
        """
        logger.info(
            f"[PLACEHOLDER] Notifying subscribers about product availability: "
            f"product_id={product_id}, sku={sku}, stock={new_stock}"
        )
        
        # TODO: Реализовать интеграцию с сервисом уведомлений
        # TODO: Реализовать поиск подписчиков
        # TODO: Реализовать отправку уведомлений

    def _get_message_key(self, event_data: Dict[str, Any]) -> str:
        """
        Генерирует ключ сообщения для партиционирования.
        
        Args:
            event_data: Данные события
            
        Returns:
            str: Ключ сообщения
        """
        payload = event_data.get('payload', {})
        product_id = payload.get('product_id')
        return f"product_{product_id}" if product_id else "unknown"


class Command(BaseCommand):
    """Django management команда для запуска catalog consumer."""
    
    help = 'Запускает Kafka consumer для обработки событий каталога товаров'

    def add_arguments(self, parser):
        """Добавляет аргументы командной строки."""
        parser.add_argument(
            '--log-level',
            type=str,
            choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
            default='INFO',
            help='Уровень логирования'
        )

    def handle(self, *args, **options):
        """Основной метод команды."""
        # Настройка логирования
        log_level = getattr(logging, options['log_level'])
        logging.getLogger().setLevel(log_level)
        
        # Проверка конфигурации Kafka
        if not hasattr(settings, 'KAFKA_BOOTSTRAP_SERVERS'):
            raise CommandError(
                "KAFKA_BOOTSTRAP_SERVERS not configured in settings. "
                "Please check your environment configuration."
            )

        # Информация о запуске
        self.stdout.write(
            self.style.SUCCESS(
                f'Starting catalog consumer with log level: {options["log_level"]}'
            )
        )

        try:
            # Создаем и запускаем consumer
            consumer = ProductEventConsumer()
            consumer.run_consumer()
            
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING('\nReceived interrupt signal. Shutting down...')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error running catalog consumer: {str(e)}')
            )
            raise CommandError(f'Catalog consumer failed: {str(e)}')
        finally:
            self.stdout.write(
                self.style.SUCCESS('Catalog consumer stopped')
            )
