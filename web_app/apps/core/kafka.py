"""
Kafka integration module for Calliope API.
Реализует синглтон продюсер для отправки сообщений в Kafka.
"""
import json
import logging
import threading
from typing import Dict, Any, Optional
from kafka import KafkaProducer
from kafka.errors import KafkaError
from django.conf import settings
from pydantic import BaseModel


logger = logging.getLogger(__name__)


class KafkaEvent(BaseModel):
    """
    Базовая модель для Kafka событий.
    
    Все события должны наследоваться от этой модели для обеспечения
    единообразной структуры и валидации данных.
    """
    event_type: str
    timestamp: float
    correlation_id: Optional[str] = None
    user_id: Optional[int] = None
    session_id: Optional[str] = None
    metadata: Dict[str, Any] = {}


class KafkaProducerSingleton:
    """
    Синглтон для Kafka продюсера.
    
    Обеспечивает единственный экземпляр продюсера для всего приложения,
    что оптимизирует использование ресурсов и соединений.
    """
    _instance: Optional['KafkaProducerSingleton'] = None
    _lock = threading.Lock()
    _producer: Optional[KafkaProducer] = None
    _is_initialized = False

    def __new__(cls) -> 'KafkaProducerSingleton':
        """Создает единственный экземпляр класса."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Инициализирует продюсер только один раз."""
        if not self._is_initialized:
            with self._lock:
                if not self._is_initialized:
                    self._initialize_producer()
                    self._is_initialized = True

    def _initialize_producer(self) -> None:
        """
        Инициализирует Kafka продюсер с настройками из Django settings.
        
        Raises:
            KafkaError: При ошибке подключения к Kafka
        """
        try:
            producer_config = {
                'bootstrap_servers': settings.KAFKA_BOOTSTRAP_SERVERS,
                'value_serializer': lambda x: json.dumps(x, default=str).encode('utf-8'),
                'key_serializer': lambda x: x.encode('utf-8') if x else None,
                'acks': settings.KAFKA_PRODUCER_CONFIG.get('acks', 'all'),
                'retries': settings.KAFKA_PRODUCER_CONFIG.get('retries', 3),
                'max_in_flight_requests_per_connection': settings.KAFKA_PRODUCER_CONFIG.get(
                    'max_in_flight_requests_per_connection', 5
                ),
                'retry_backoff_ms': settings.KAFKA_PRODUCER_CONFIG.get('retry_backoff_ms', 100),
                'request_timeout_ms': settings.KAFKA_PRODUCER_CONFIG.get('request_timeout_ms', 30000),
                'compression_type': settings.KAFKA_PRODUCER_CONFIG.get('compression_type', 'gzip'),
            }
            
            self._producer = KafkaProducer(**producer_config)
            logger.info("Kafka producer initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Kafka producer: {e}")
            self._producer = None
            raise KafkaError(f"Failed to initialize Kafka producer: {e}")

    def send_event(
        self, 
        topic: str, 
        event: KafkaEvent, 
        key: Optional[str] = None,
        partition: Optional[int] = None
    ) -> bool:
        """
        Отправляет событие в указанный Kafka топик.
        
        Args:
            topic: Название топика
            event: Событие для отправки (должно быть экземпляром KafkaEvent)
            key: Ключ сообщения для партиционирования
            partition: Конкретная партиция (опционально)
            
        Returns:
            bool: True если сообщение отправлено успешно, False иначе
        """
        if not self._producer:
            logger.error("Kafka producer is not initialized")
            return False

        try:
            # Валидируем событие
            if not isinstance(event, KafkaEvent):
                raise ValueError("Event must be an instance of KafkaEvent")
            
            # Преобразуем событие в dict для отправки
            event_data = event.model_dump()
            
            # Отправляем сообщение
            future = self._producer.send(
                topic=topic,
                value=event_data,
                key=key,
                partition=partition
            )
            
            # Ожидаем подтверждения отправки (timeout 10 секунд)
            record_metadata = future.get(timeout=10)
            
            logger.info(
                f"Event sent successfully to topic '{topic}', "
                f"partition {record_metadata.partition}, "
                f"offset {record_metadata.offset}"
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to send event to topic '{topic}': {e}")
            return False

    def send_event_async(
        self, 
        topic: str, 
        event: KafkaEvent, 
        key: Optional[str] = None,
        partition: Optional[int] = None,
        callback=None
    ) -> Optional[Any]:
        """
        Асинхронно отправляет событие в указанный Kafka топик.
        
        Args:
            topic: Название топика
            event: Событие для отправки
            key: Ключ сообщения для партиционирования
            partition: Конкретная партиция (опционально)
            callback: Функция обратного вызова для обработки результата
            
        Returns:
            Future object или None в случае ошибки
        """
        if not self._producer:
            logger.error("Kafka producer is not initialized")
            return None

        try:
            # Валидируем событие
            if not isinstance(event, KafkaEvent):
                raise ValueError("Event must be an instance of KafkaEvent")
            
            # Преобразуем событие в dict для отправки
            event_data = event.model_dump()
            
            # Отправляем сообщение асинхронно
            future = self._producer.send(
                topic=topic,
                value=event_data,
                key=key,
                partition=partition
            )
            
            # Добавляем callback если предоставлен
            if callback:
                future.add_callback(callback)
                
            return future
            
        except Exception as e:
            logger.error(f"Failed to send async event to topic '{topic}': {e}")
            return None

    def flush(self, timeout: Optional[float] = None) -> None:
        """
        Форсирует отправку всех буферизованных сообщений.
        
        Args:
            timeout: Максимальное время ожидания в секундах
        """
        if self._producer:
            try:
                self._producer.flush(timeout=timeout)
                logger.debug("Kafka producer flushed successfully")
            except Exception as e:
                logger.error(f"Failed to flush Kafka producer: {e}")

    def close(self) -> None:
        """Закрывает соединение с Kafka."""
        if self._producer:
            try:
                self._producer.close()
                logger.info("Kafka producer closed successfully")
            except Exception as e:
                logger.error(f"Failed to close Kafka producer: {e}")
            finally:
                self._producer = None
                self._is_initialized = False

    @property
    def is_connected(self) -> bool:
        """Проверяет, инициализирован ли продюсер."""
        return self._producer is not None


# Глобальный экземпляр продюсера (ленивая инициализация)
_kafka_producer = None

def get_kafka_producer():
    """Получить глобальный экземпляр Kafka producer с ленивой инициализацией."""
    global _kafka_producer
    if _kafka_producer is None:
        try:
            _kafka_producer = KafkaProducerSingleton()
        except Exception as e:
            logger.error(f"Failed to initialize Kafka producer: {e}")
            # Возвращаем заглушку, если Kafka недоступен
            _kafka_producer = MockKafkaProducer()
    return _kafka_producer


class MockKafkaProducer:
    """Заглушка для Kafka producer когда Kafka недоступен."""
    
    def send_event(self, topic, event, key=None):
        logger.warning(f"Kafka unavailable, skipping event to topic '{topic}'")
        return False
    
    def send_event_async(self, topic, event, key=None):
        logger.warning(f"Kafka unavailable, skipping async event to topic '{topic}'")
        return None
    
    @property
    def is_connected(self):
        return False


def send_kafka_event(
    topic: str, 
    event: KafkaEvent, 
    key: Optional[str] = None, 
    async_send: bool = False
) -> bool:
    """
    Удобная функция для отправки событий в Kafka.
    
    Args:
        topic: Название топика
        event: Событие для отправки
        key: Ключ сообщения
        async_send: Использовать асинхронную отправку
        
    Returns:
        bool: True если сообщение отправлено успешно
    """
    try:
        producer = get_kafka_producer()
        if async_send:
            future = producer.send_event_async(topic, event, key)
            return future is not None
        else:
            return producer.send_event(topic, event, key)
    except Exception as e:
        logger.error(f"Error sending Kafka event: {e}")
        return False


def create_event(
    event_type: str,
    timestamp: Optional[float] = None,
    correlation_id: Optional[str] = None,
    user_id: Optional[int] = None,
    session_id: Optional[str] = None,
    **metadata
) -> KafkaEvent:
    """
    Создает событие Kafka с базовыми полями.
    
    Args:
        event_type: Тип события
        timestamp: Временная метка (по умолчанию текущее время)
        correlation_id: ID корреляции для трассировки
        user_id: ID пользователя
        session_id: ID сессии
        **metadata: Дополнительные данные события
        
    Returns:
        KafkaEvent: Готовое событие для отправки
    """
    import time
    
    if timestamp is None:
        timestamp = time.time()
        
    return KafkaEvent(
        event_type=event_type,
        timestamp=timestamp,
        correlation_id=correlation_id,
        user_id=user_id,
        session_id=session_id,
        metadata=metadata
    )
