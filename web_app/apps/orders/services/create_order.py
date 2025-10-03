"""Сервис создания заказа."""
import uuid
from datetime import datetime
from typing import List
import logging

from django.db import transaction
from django.conf import settings

from apps.catalog.interfaces.product_repository import IProductRepository
from apps.catalog.domain.entities import ProductId
from apps.catalog.repos.factory import get_product_repo
from apps.orders.interfaces import IOrderRepository
from apps.orders.repos.factory import get_order_repo
from apps.orders.domain.entities import (
    Order, OrderId, OrderItem, OrderItemId, OrderStatus,
    CustomerInfo, ProductSnapshot, Money
)
from apps.orders.dtos import CreateOrderInDTO, OrderOutDTO
from apps.core.kafka import send_kafka_event
from apps.core.events import create_order_event, OrderEvent

__all__ = ["CreateOrderService", "OrderCreationError", "ProductNotAvailableError"]

logger = logging.getLogger(__name__)


class OrderCreationError(Exception):
    """Базовая ошибка создания заказа."""
    pass


class ProductNotAvailableError(OrderCreationError):
    """Товар недоступен для заказа."""
    pass


class CreateOrderService:
    """Сервис создания заказа из корзины или отдельных позиций."""

    def __init__(
        self,
        order_repo: IOrderRepository | None = None,
        product_repo: IProductRepository | None = None,
    ):
        self._order_repo = order_repo or get_order_repo()
        self._product_repo = product_repo or get_product_repo()

    def execute(self, dto: CreateOrderInDTO) -> OrderOutDTO:
        """Создать заказ.

        Параметры
        ---------
        dto : CreateOrderInDTO
            Данные для создания заказа.

        Возвращает
        ----------
        OrderOutDTO
            Созданный заказ.

        Исключения
        ----------
        OrderCreationError
            Ошибка при создании заказа.
        ProductNotAvailableError
            Один из товаров недоступен.
        """
        # Валидируем и собираем позиции
        order_items = self._prepare_order_items(dto.items)
        
        # Генерируем уникальный номер заказа
        order_number = self._generate_order_number()
        
        # Информация о покупателе
        customer_info = CustomerInfo(
            full_name=dto.full_name,
            phone=dto.phone,
            address=dto.address,
        )
        
        # Создаем доменную сущность заказа
        now = datetime.now()
        order = Order(
            id=OrderId(0),  # Будет заменен в репозитории
            order_number=order_number,
            user_id=dto.user_id,
            customer_info=customer_info,
            status=OrderStatus.PENDING,
            items=order_items,
            created_at=now,
            updated_at=now,
        )
        
        # Сохраняем в репозитории
        saved_order = self._order_repo.create(order)
        
        # Отправляем событие в Kafka после успешного commit транзакции
        transaction.on_commit(
            lambda: self._send_order_created_event(saved_order, dto)
        )
        
        # Преобразуем в DTO ответа
        return self._to_output_dto(saved_order)

    def _prepare_order_items(self, items_data: List) -> List[OrderItem]:
        """Подготовить позиции заказа с валидацией."""
        order_items = []
        
        for item_dto in items_data:
            # Получаем актуальную информацию о товаре
            product = self._product_repo.get_by_id(ProductId(item_dto.product_id))
            if not product:
                raise ProductNotAvailableError(f"Product {item_dto.product_id} not found")
            
            if not product.is_active:
                raise ProductNotAvailableError(f"Product {product.name} is not active")
            
            if product.stock < item_dto.quantity:
                raise ProductNotAvailableError(
                    f"Insufficient stock for {product.name}. "
                    f"Available: {product.stock}, requested: {item_dto.quantity}"
                )
            
            # Создаем снимок товара
            product_snapshot = ProductSnapshot(
                product_id=product.id.value,
                name=product.name,
                sku=product.sku,
            )
            
            # Создаем позицию заказа
            order_item = OrderItem(
                id=OrderItemId(0),  # Будет заменен в репозитории
                product_snapshot=product_snapshot,
                quantity=item_dto.quantity,
                price=Money(product.price.amount),  # Текущая цена товара
            )
            order_items.append(order_item)
        
        return order_items

    def _generate_order_number(self) -> str:
        """Сгенерировать уникальный номер заказа."""
        # Используем UUID4 для уникальности
        return f"ORD-{uuid.uuid4().hex[:12].upper()}"

    def _to_output_dto(self, order: Order) -> OrderOutDTO:
        """Преобразовать доменную сущность в DTO ответа."""
        from apps.orders.dtos import (
            OrderItemOutDTO, ProductSnapshotDTO, CustomerInfoDTO
        )
        
        # Преобразуем позиции
        items_dto = []
        for item in order.items:
            product_snapshot_dto = ProductSnapshotDTO(
                product_id=item.product_snapshot.product_id,
                name=item.product_snapshot.name,
                sku=item.product_snapshot.sku,
            )
            
            item_dto = OrderItemOutDTO(
                id=item.id.value,
                product_snapshot=product_snapshot_dto,
                quantity=item.quantity,
                price=item.price.amount,
                currency=item.price.currency,
                total_price=item.total_price.amount,
            )
            items_dto.append(item_dto)
        
        # Информация о покупателе
        customer_dto = CustomerInfoDTO(
            full_name=order.customer_info.full_name,
            phone=order.customer_info.phone,
            address=order.customer_info.address,
        )
        
        return OrderOutDTO(
            id=order.id.value,
            order_number=order.order_number,
            user_id=order.user_id,
            customer_info=customer_dto,
            status=order.status.value,
            items=items_dto,
            total_amount=order.total_amount.amount,
            currency=order.total_amount.currency,
            items_count=order.items_count,
            created_at=order.created_at,
            updated_at=order.updated_at,
            paid_at=order.paid_at,
            delivered_at=order.delivered_at,
        )

    def _send_order_created_event(self, order: Order, original_dto: CreateOrderInDTO) -> None:
        """
        Отправляет событие order.created в Kafka.
        
        Параметры
        ---------
        order : Order
            Созданный заказ
        original_dto : CreateOrderInDTO
            Исходные данные для создания заказа
        """
        try:
            # Собираем SKU товаров из заказа
            item_skus = [item.product_snapshot.sku for item in order.items]
            
            # Создаем событие согласно структуре из ТЗ
            event = create_order_event(
                event_type=OrderEvent.EventTypes.ORDER_CREATED,
                order_id=order.id.value,
                user_id=order.user_id,
                total_amount=float(order.total_amount.amount),
                status=order.status.value,
                correlation_id=str(uuid.uuid4()),
                # Дополнительные поля согласно ТЗ
                currency=order.total_amount.currency,
                item_skus=item_skus,
                order_number=order.order_number,
                customer_info={
                    "full_name": order.customer_info.full_name,
                    "phone": order.customer_info.phone,
                    "address": order.customer_info.address,
                },
                items_count=order.items_count,
                event_id=str(uuid.uuid4()),
                event_name="order.created",
                event_version="1.0",
                produced_at=datetime.now().isoformat(),
            )
            
            # Отправляем в топик order_events
            topic = settings.KAFKA_TOPICS['order_events']
            success = send_kafka_event(
                topic=topic,
                event=event,
                key=f"order_{order.id.value}",
                async_send=True  # Используем асинхронную отправку для лучшей производительности
            )
            
            if success:
                logger.info(
                    f"Order created event sent successfully for order {order.order_number} "
                    f"(ID: {order.id.value})"
                )
            else:
                logger.error(
                    f"Failed to send order created event for order {order.order_number} "
                    f"(ID: {order.id.value})"
                )
                
        except Exception as e:
            # Логируем ошибку, но не прерываем основной поток
            # заказ уже создан в БД, поэтому отказ Kafka не критичен
            logger.error(
                f"Error sending order created event for order {order.order_number} "
                f"(ID: {order.id.value}): {e}",
                exc_info=True
            ) 