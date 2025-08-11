"""Сервис получения списка заказов пользователя."""
from apps.orders.interfaces import IOrderRepository
from apps.orders.repos.factory import get_order_repo
from apps.orders.dtos import OrderListOutDTO, OrderSummaryOutDTO

__all__ = ["ListUserOrdersService"]


class ListUserOrdersService:
    """Сервис получения списка заказов пользователя с пагинацией."""

    def __init__(self, order_repo: IOrderRepository | None = None):
        self._order_repo = order_repo or get_order_repo()

    def execute(self, user_id: int, page: int = 1, per_page: int = 20) -> OrderListOutDTO:
        """Получить список заказов пользователя.

        Параметры
        ---------
        user_id : int
            Идентификатор пользователя.
        page : int
            Номер страницы (начиная с 1).
        per_page : int
            Количество заказов на странице.

        Возвращает
        ----------
        OrderListOutDTO
            Список заказов с пагинацией.
        """
        # Валидация параметров
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 20

        # Вычисляем offset
        offset = (page - 1) * per_page

        # Получаем заказы
        orders = self._order_repo.list_by_user(user_id, limit=per_page, offset=offset)
        
        # Получаем общее количество
        total_count = self._order_repo.count_by_user(user_id)

        # Преобразуем в DTO
        order_summaries = [self._to_summary_dto(order) for order in orders]

        # Вычисляем общее количество страниц
        total_pages = (total_count + per_page - 1) // per_page

        return OrderListOutDTO(
            orders=order_summaries,
            total_count=total_count,
            page=page,
            per_page=per_page,
            total_pages=total_pages,
        )

    def _to_summary_dto(self, order) -> OrderSummaryOutDTO:
        """Преобразовать заказ в краткий DTO."""
        return OrderSummaryOutDTO(
            id=order.id.value,
            order_number=order.order_number,
            status=order.status.value,
            total_amount=order.total_amount.amount,
            currency=order.total_amount.currency,
            items_count=order.items_count,
            created_at=order.created_at,
        ) 