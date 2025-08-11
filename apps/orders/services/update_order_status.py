"""Сервис обновления статуса заказа."""
from django.utils import timezone

from apps.orders.interfaces import IOrderRepository
from apps.orders.repos.factory import get_order_repo
from apps.orders.domain.entities import OrderId, OrderStatus
from apps.orders.dtos import UpdateOrderStatusInDTO, OrderOutDTO

__all__ = ["UpdateOrderStatusService", "OrderNotFoundError", "InvalidStatusTransitionError"]


class OrderNotFoundError(Exception):
    """Заказ не найден."""
    pass


class InvalidStatusTransitionError(Exception):
    """Недопустимый переход статуса."""
    pass


class UpdateOrderStatusService:
    """Сервис обновления статуса заказа с бизнес-правилами."""

    def __init__(self, order_repo: IOrderRepository | None = None):
        self._order_repo = order_repo or get_order_repo()

    def execute(self, dto: UpdateOrderStatusInDTO) -> OrderOutDTO:
        """Обновить статус заказа.

        Параметры
        ---------
        dto : UpdateOrderStatusInDTO
            Данные для обновления статуса.

        Возвращает
        ----------
        OrderOutDTO
            Обновленный заказ.

        Исключения
        ----------
        OrderNotFoundError
            Заказ не найден.
        InvalidStatusTransitionError
            Недопустимый переход статуса.
        """
        # Получаем заказ
        order = self._order_repo.get_by_id(OrderId(dto.order_id))
        if not order:
            raise OrderNotFoundError(f"Order {dto.order_id} not found")

        # Парсим новый статус
        try:
            new_status = OrderStatus(dto.new_status)
        except ValueError:
            raise InvalidStatusTransitionError(f"Invalid status: {dto.new_status}")

        # Применяем переход статуса через доменные методы
        now = timezone.now()
        
        if new_status == OrderStatus.PAID:
            order.mark_as_paid(now)
        elif new_status == OrderStatus.SHIPPED:
            order.mark_as_shipped()
        elif new_status == OrderStatus.DELIVERED:
            order.mark_as_delivered(now)
        elif new_status == OrderStatus.CANCELLED:
            order.cancel()
        else:
            raise InvalidStatusTransitionError(
                f"Transition to {new_status.value} is not supported"
            )

        # Сохраняем изменения
        updated_order = self._order_repo.update(order)
        
        return self._to_output_dto(updated_order)

    def _to_output_dto(self, order) -> OrderOutDTO:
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