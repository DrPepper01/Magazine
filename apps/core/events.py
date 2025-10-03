"""
Kafka events models for Calliope API.
Определяет специфические события для каждой предметной области.
"""
import time
from typing import Optional, Dict, Any, List
from apps.core.kafka import KafkaEvent


class UserEvent(KafkaEvent):
    """События пользователей."""
    
    class EventTypes:
        USER_REGISTERED = "user.registered"
        USER_LOGGED_IN = "user.logged_in"
        USER_LOGGED_OUT = "user.logged_out"
        USER_PROFILE_UPDATED = "user.profile_updated"
        USER_PASSWORD_CHANGED = "user.password_changed"
        USER_DELETED = "user.deleted"


class CartEvent(KafkaEvent):
    """События корзины покупок."""
    
    class EventTypes:
        CART_CREATED = "cart.created"
        ITEM_ADDED = "cart.item_added"
        ITEM_UPDATED = "cart.item_updated"
        ITEM_REMOVED = "cart.item_removed"
        CART_CLEARED = "cart.cleared"
        CART_ABANDONED = "cart.abandoned"
        CART_CONVERTED = "cart.converted"


class OrderEvent(KafkaEvent):
    """События заказов."""
    
    class EventTypes:
        ORDER_CREATED = "order.created"
        ORDER_CONFIRMED = "order.confirmed"
        ORDER_CANCELLED = "order.cancelled"
        ORDER_SHIPPED = "order.shipped"
        ORDER_DELIVERED = "order.delivered"
        ORDER_REFUNDED = "order.refunded"
        PAYMENT_PROCESSED = "order.payment_processed"
        PAYMENT_FAILED = "order.payment_failed"


class CatalogEvent(KafkaEvent):
    """События каталога товаров."""
    
    class EventTypes:
        PRODUCT_CREATED = "catalog.product_created"
        PRODUCT_UPDATED = "catalog.product_updated"
        PRODUCT_DELETED = "catalog.product_deleted"
        PRODUCT_VIEWED = "catalog.product_viewed"
        PRODUCT_STOCK_CHANGED = "product.stock_changed"
        CATEGORY_CREATED = "catalog.category_created"
        CATEGORY_UPDATED = "catalog.category_updated"
        INVENTORY_UPDATED = "catalog.inventory_updated"


class SystemEvent(KafkaEvent):
    """Системные события."""
    
    class EventTypes:
        API_REQUEST = "system.api_request"
        API_ERROR = "system.api_error"
        HEALTH_CHECK = "system.health_check"
        MAINTENANCE_MODE = "system.maintenance_mode"
        SERVICE_STARTED = "system.service_started"
        SERVICE_STOPPED = "system.service_stopped"


def create_user_event(
    event_type: str,
    user_id: int,
    email: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    correlation_id: Optional[str] = None,
    session_id: Optional[str] = None,
    **metadata
) -> UserEvent:
    """
    Создает событие пользователя.
    
    Args:
        event_type: Тип события из UserEvent.EventTypes
        user_id: ID пользователя
        email: Email пользователя
        first_name: Имя пользователя
        last_name: Фамилия пользователя
        correlation_id: ID корреляции
        session_id: ID сессии
        **metadata: Дополнительные данные
        
    Returns:
        UserEvent: Готовое событие пользователя
    """
    event_data = {
        'user_id': user_id,
    }
    
    if email:
        event_data['email'] = email
    if first_name:
        event_data['first_name'] = first_name
    if last_name:
        event_data['last_name'] = last_name
        
    event_data.update(metadata)
    
    return UserEvent(
        event_type=event_type,
        timestamp=time.time(),
        correlation_id=correlation_id,
        user_id=user_id,
        session_id=session_id,
        metadata=event_data
    )


def create_cart_event(
    event_type: str,
    cart_id: int,
    user_id: Optional[int] = None,
    item_id: Optional[int] = None,
    product_id: Optional[int] = None,
    quantity: Optional[int] = None,
    price: Optional[float] = None,
    correlation_id: Optional[str] = None,
    session_id: Optional[str] = None,
    **metadata
) -> CartEvent:
    """
    Создает событие корзины.
    
    Args:
        event_type: Тип события из CartEvent.EventTypes
        cart_id: ID корзины
        user_id: ID пользователя
        item_id: ID товара в корзине
        product_id: ID товара
        quantity: Количество
        price: Цена
        correlation_id: ID корреляции
        session_id: ID сессии
        **metadata: Дополнительные данные
        
    Returns:
        CartEvent: Готовое событие корзины
    """
    event_data = {
        'cart_id': cart_id,
    }
    
    if item_id:
        event_data['item_id'] = item_id
    if product_id:
        event_data['product_id'] = product_id
    if quantity:
        event_data['quantity'] = quantity
    if price:
        event_data['price'] = price
        
    event_data.update(metadata)
    
    return CartEvent(
        event_type=event_type,
        timestamp=time.time(),
        correlation_id=correlation_id,
        user_id=user_id,
        session_id=session_id,
        metadata=event_data
    )


def create_order_event(
    event_type: str,
    order_id: int,
    user_id: int,
    total_amount: Optional[float] = None,
    status: Optional[str] = None,
    payment_method: Optional[str] = None,
    delivery_address: Optional[str] = None,
    correlation_id: Optional[str] = None,
    session_id: Optional[str] = None,
    **metadata
) -> OrderEvent:
    """
    Создает событие заказа.
    
    Args:
        event_type: Тип события из OrderEvent.EventTypes
        order_id: ID заказа
        user_id: ID пользователя
        total_amount: Общая сумма заказа
        status: Статус заказа
        payment_method: Способ оплаты
        delivery_address: Адрес доставки
        correlation_id: ID корреляции
        session_id: ID сессии
        **metadata: Дополнительные данные
        
    Returns:
        OrderEvent: Готовое событие заказа
    """
    event_data = {
        'order_id': order_id,
        'user_id': user_id,
    }
    
    if total_amount:
        event_data['total_amount'] = total_amount
    if status:
        event_data['status'] = status
    if payment_method:
        event_data['payment_method'] = payment_method
    if delivery_address:
        event_data['delivery_address'] = delivery_address
        
    event_data.update(metadata)
    
    return OrderEvent(
        event_type=event_type,
        timestamp=time.time(),
        correlation_id=correlation_id,
        user_id=user_id,
        session_id=session_id,
        metadata=event_data
    )


def create_catalog_event(
    event_type: str,
    product_id: Optional[int] = None,
    category_id: Optional[int] = None,
    user_id: Optional[int] = None,
    product_name: Optional[str] = None,
    price: Optional[float] = None,
    stock_quantity: Optional[int] = None,
    correlation_id: Optional[str] = None,
    session_id: Optional[str] = None,
    **metadata
) -> CatalogEvent:
    """
    Создает событие каталога.
    
    Args:
        event_type: Тип события из CatalogEvent.EventTypes
        product_id: ID товара
        category_id: ID категории
        user_id: ID пользователя (для событий просмотра)
        product_name: Название товара
        price: Цена товара
        stock_quantity: Количество на складе
        correlation_id: ID корреляции
        session_id: ID сессии
        **metadata: Дополнительные данные
        
    Returns:
        CatalogEvent: Готовое событие каталога
    """
    event_data = {}
    
    if product_id:
        event_data['product_id'] = product_id
    if category_id:
        event_data['category_id'] = category_id
    if product_name:
        event_data['product_name'] = product_name
    if price:
        event_data['price'] = price
    if stock_quantity is not None:
        event_data['stock_quantity'] = stock_quantity
        
    event_data.update(metadata)
    
    return CatalogEvent(
        event_type=event_type,
        timestamp=time.time(),
        correlation_id=correlation_id,
        user_id=user_id,
        session_id=session_id,
        metadata=event_data
    )


def create_product_stock_changed_event(
    product_id: int,
    sku: str,
    old_stock: int,
    new_stock: int,
    correlation_id: Optional[str] = None,
    **metadata
) -> CatalogEvent:
    """
    Создает событие изменения остатков товара согласно ТЗ.
    
    Структура события:
    {
      "event_id": "uuid4",
      "event_name": "product.stock_changed",
      "event_version": "1.0", 
      "produced_at": "iso_timestamp_utc",
      "payload": {
        "product_id": 789,
        "sku": "SKU-XYZ",
        "old_stock": 10,
        "new_stock": 9
      }
    }
    
    Args:
        product_id: ID товара
        sku: SKU товара
        old_stock: Предыдущий остаток на складе
        new_stock: Новый остаток на складе
        correlation_id: ID корреляции
        **metadata: Дополнительные данные
        
    Returns:
        CatalogEvent: Готовое событие изменения остатков
    """
    event_data = {
        'product_id': product_id,
        'sku': sku,
        'old_stock': old_stock,
        'new_stock': new_stock,
    }
    
    event_data.update(metadata)
    
    return CatalogEvent(
        event_type=CatalogEvent.EventTypes.PRODUCT_STOCK_CHANGED,
        timestamp=time.time(),
        correlation_id=correlation_id,
        user_id=None,  # События изменения остатков не привязаны к конкретному пользователю
        session_id=None,
        metadata=event_data
    )


def create_system_event(
    event_type: str,
    service_name: Optional[str] = None,
    endpoint: Optional[str] = None,
    method: Optional[str] = None,
    status_code: Optional[int] = None,
    response_time: Optional[float] = None,
    error_message: Optional[str] = None,
    correlation_id: Optional[str] = None,
    session_id: Optional[str] = None,
    **metadata
) -> SystemEvent:
    """
    Создает системное событие.
    
    Args:
        event_type: Тип события из SystemEvent.EventTypes
        service_name: Название сервиса
        endpoint: Эндпоинт API
        method: HTTP метод
        status_code: HTTP статус код
        response_time: Время ответа в мс
        error_message: Сообщение об ошибке
        correlation_id: ID корреляции
        session_id: ID сессии
        **metadata: Дополнительные данные
        
    Returns:
        SystemEvent: Готовое системное событие
    """
    event_data = {}
    
    if service_name:
        event_data['service_name'] = service_name
    if endpoint:
        event_data['endpoint'] = endpoint
    if method:
        event_data['method'] = method
    if status_code:
        event_data['status_code'] = status_code
    if response_time:
        event_data['response_time'] = response_time
    if error_message:
        event_data['error_message'] = error_message
        
    event_data.update(metadata)
    
    return SystemEvent(
        event_type=event_type,
        timestamp=time.time(),
        correlation_id=correlation_id,
        user_id=None,  # Системные события обычно не привязаны к пользователю
        session_id=session_id,
        metadata=event_data
    )


def create_user_registered_event(
    user_id: int,
    email: str,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    phone: Optional[str] = None,
    correlation_id: Optional[str] = None,
    **metadata
) -> UserEvent:
    """
    Создает событие регистрации пользователя.
    
    Args:
        user_id: ID пользователя
        email: Email пользователя
        first_name: Имя пользователя
        last_name: Фамилия пользователя
        phone: Телефон пользователя
        correlation_id: ID корреляции
        **metadata: Дополнительные данные
        
    Returns:
        UserEvent: Готовое событие регистрации пользователя
    """
    event_data = {
        'user_id': user_id,
        'email': email,
    }
    
    if first_name:
        event_data['first_name'] = first_name
    if last_name:
        event_data['last_name'] = last_name
    if phone:
        event_data['phone'] = phone
        
    event_data.update(metadata)
    
    return UserEvent(
        event_type=UserEvent.EventTypes.USER_REGISTERED,
        timestamp=time.time(),
        correlation_id=correlation_id,
        user_id=user_id,
        session_id=None,
        metadata=event_data
    )


def create_order_shipped_event(
    order_id: int,
    order_number: str,
    user_id: int,
    tracking_number: Optional[str] = None,
    shipping_company: Optional[str] = None,
    estimated_delivery: Optional[str] = None,
    correlation_id: Optional[str] = None,
    **metadata
) -> OrderEvent:
    """
    Создает событие отправки заказа.
    
    Args:
        order_id: ID заказа
        order_number: Номер заказа
        user_id: ID пользователя
        tracking_number: Трек-номер для отслеживания
        shipping_company: Транспортная компания
        estimated_delivery: Предполагаемая дата доставки
        correlation_id: ID корреляции
        **metadata: Дополнительные данные
        
    Returns:
        OrderEvent: Готовое событие отправки заказа
    """
    event_data = {
        'order_id': order_id,
        'order_number': order_number,
        'user_id': user_id,
    }
    
    if tracking_number:
        event_data['tracking_number'] = tracking_number
    if shipping_company:
        event_data['shipping_company'] = shipping_company
    if estimated_delivery:
        event_data['estimated_delivery'] = estimated_delivery
        
    event_data.update(metadata)
    
    return OrderEvent(
        event_type=OrderEvent.EventTypes.ORDER_SHIPPED,
        timestamp=time.time(),
        correlation_id=correlation_id,
        user_id=user_id,
        session_id=None,
        metadata=event_data
    )
