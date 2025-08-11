"""Сервис получения заказа."""
from apps.orders.interfaces import IOrderRepository
from apps.orders.repos.factory import get_order_repo
from apps.orders.domain.entities import OrderId
from apps.orders.dtos import GetOrderInDTO, OrderOutDTO

__all__ = ["GetOrderService", "OrderNotFoundError"]


class OrderNotFoundError(Exception):
    """Заказ не найден."""
    pass


class GetOrderService:
    """Сервис получения заказа по различным критериям."""

    def __init__(self, order_repo: IOrderRepository | None = None):
        self._order_repo = order_repo or get_order_repo()

    def execute(self, dto: GetOrderInDTO) -> OrderOutDTO:
        """Получить заказ.

        Параметры
        ---------
        dto : GetOrderInDTO
            Критерии поиска заказа.

        Возвращает
        ----------
        OrderOutDTO
            Найденный заказ.

        Исключения
        ----------
        OrderNotFoundError
            Заказ не найден.
        """
        order = None
        
        # Поиск по ID
        if dto.order_id:
            order = self._order_repo.get_by_id(OrderId(dto.order_id))
        
        # Поиск по номеру заказа
        elif dto.order_number:
            order = self._order_repo.get_by_order_number(dto.order_number)
        
        if not order:
            raise OrderNotFoundError("Order not found")
        
        # Проверяем права доступа (если указан user_id)
        if dto.user_id is not None and order.user_id != dto.user_id:
            raise OrderNotFoundError("Order not found")  # Не раскрываем факт существования
        
        return self._to_output_dto(order)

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