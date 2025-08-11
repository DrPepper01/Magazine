"""Django-реализация репозитория заказов."""
from typing import List, Optional
from django.db import transaction

from apps.orders.models import Order as DjangoOrder, OrderItem as DjangoOrderItem
from apps.orders.domain.entities import (
    Order, OrderId, OrderItem, OrderItemId, OrderStatus,
    CustomerInfo, ProductSnapshot, Money
)
from apps.orders.interfaces import IOrderRepository

__all__ = ["DjangoOrderRepository"]


class DjangoOrderRepository(IOrderRepository):
    """Django-реализация репозитория заказов на базе ORM."""

    @transaction.atomic
    def create(self, order: Order) -> Order:
        """Создать новый заказ в БД."""
        django_order = DjangoOrder.objects.create(
            order_number=order.order_number,
            user_id=order.user_id,  # Слабая связь по ID
            full_name=order.customer_info.full_name,
            phone=order.customer_info.phone,
            address=order.customer_info.address,
            status=order.status.value,
            total_amount=order.total_amount.amount,
            currency=order.total_amount.currency,
        )
        
        # Создаем позиции заказа
        for item in order.items:
            DjangoOrderItem.objects.create(
                order=django_order,
                product_id=item.product_snapshot.product_id,
                product_name_snapshot=item.product_snapshot.name,
                sku_snapshot=item.product_snapshot.sku,
                quantity=item.quantity,
                price=item.price.amount,
            )
        
        return self._to_domain(django_order)

    def get_by_id(self, order_id: OrderId) -> Optional[Order]:
        """Получить заказ по ID."""
        try:
            django_order = self._get_order_queryset().get(id=order_id.value)
            return self._to_domain(django_order)
        except DjangoOrder.DoesNotExist:
            return None

    def get_by_order_number(self, order_number: str) -> Optional[Order]:
        """Получить заказ по номеру."""
        try:
            django_order = self._get_order_queryset().get(order_number=order_number)
            return self._to_domain(django_order)
        except DjangoOrder.DoesNotExist:
            return None

    def list_by_user(self, user_id: int, limit: int = 50, offset: int = 0) -> List[Order]:
        """Получить заказы пользователя с пагинацией."""
        orders = (
            self._get_order_queryset()
            .filter(user_id=user_id)
            .order_by('-created_at')[offset:offset + limit]
        )
        return [self._to_domain(order) for order in orders]

    def list_by_status(self, status: OrderStatus, limit: int = 50, offset: int = 0) -> List[Order]:
        """Получить заказы по статусу с пагинацией."""
        orders = (
            self._get_order_queryset()
            .filter(status=status.value)
            .order_by('-created_at')[offset:offset + limit]
        )
        return [self._to_domain(order) for order in orders]

    @transaction.atomic
    def update(self, order: Order) -> Order:
        """Обновить заказ."""
        django_order = DjangoOrder.objects.select_for_update().get(id=order.id.value)
        
        # Обновляем основные поля
        django_order.status = order.status.value
        django_order.full_name = order.customer_info.full_name
        django_order.phone = order.customer_info.phone
        django_order.address = order.customer_info.address
        django_order.total_amount = order.total_amount.amount
        django_order.currency = order.total_amount.currency
        django_order.paid_at = order.paid_at
        django_order.delivered_at = order.delivered_at
        django_order.updated_at = order.updated_at
        
        django_order.save()
        
        return self._to_domain(django_order)

    def count_by_user(self, user_id: int) -> int:
        """Подсчитать количество заказов пользователя."""
        return DjangoOrder.objects.filter(user_id=user_id).count()

    def exists_by_order_number(self, order_number: str) -> bool:
        """Проверить существование заказа по номеру."""
        return DjangoOrder.objects.filter(order_number=order_number).exists()

    # Приватные методы --------------------------------------------------------

    def _get_order_queryset(self):
        """Базовый QuerySet для заказов с предзагрузкой."""
        return DjangoOrder.objects.prefetch_related('items')

    def _to_domain(self, django_order: DjangoOrder) -> Order:
        """Преобразовать Django-модель в доменную сущность."""
        # Преобразуем позиции
        items = []
        for django_item in django_order.items.all():
            product_snapshot = ProductSnapshot(
                product_id=django_item.product_id,
                name=django_item.product_name_snapshot,
                sku=django_item.sku_snapshot,
            )
            
            item = OrderItem(
                id=OrderItemId(django_item.id),
                product_snapshot=product_snapshot,
                quantity=django_item.quantity,
                price=Money(django_item.price, django_order.currency),
            )
            items.append(item)

        # Информация о покупателе
        customer_info = CustomerInfo(
            full_name=django_order.full_name,
            phone=django_order.phone,
            address=django_order.address,
        )

        # Создаем доменную сущность
        return Order(
            id=OrderId(django_order.id),
            order_number=django_order.order_number,
            user_id=django_order.user_id,
            customer_info=customer_info,
            status=OrderStatus(django_order.status),
            items=items,
            created_at=django_order.created_at,
            updated_at=django_order.updated_at,
            paid_at=django_order.paid_at,
            delivered_at=django_order.delivered_at,
        ) 