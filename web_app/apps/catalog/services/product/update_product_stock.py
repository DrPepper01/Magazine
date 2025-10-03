import logging
from decimal import Decimal
from django.db import transaction
from django.conf import settings

from ...domain.entities import ProductId
from ...interfaces import IProductRepository
from ...dtos.product_dtos import ProductDetailOutDTO
from apps.core.events import create_product_stock_changed_event
from apps.core.kafka import send_kafka_event

logger = logging.getLogger(__name__)


class InsufficientStockError(Exception):
    """Недостаточно товара на складе"""
    pass


class UpdateProductStockService:
    """Use-case: Обновление остатков продукта"""

    def __init__(self, product_repo: IProductRepository):
        self._repo = product_repo

    def execute(
        self, 
        product_id: int,
        quantity_delta: int,
        allow_negative: bool = False
    ) -> ProductDetailOutDTO:
        """
        Обновляет остатки продукта и отправляет событие product.stock_changed в Kafka.
        
        Args:
            product_id: ID продукта
            quantity_delta: Изменение количества (может быть отрицательным)
            allow_negative: Разрешить отрицательные остатки
            
        Raises:
            InsufficientStockError: Если недостаточно товара на складе
        """
        # Получаем текущий продукт
        product = self._repo.get_by_id(ProductId(product_id))
        if not product:
            raise ValueError(f"Продукт с ID {product_id} не найден")

        # Сохраняем старый остаток для события
        old_stock = product.stock

        # Проверяем достаточность остатков
        if not allow_negative and (product.stock + quantity_delta) < 0:
            raise InsufficientStockError(
                f"Недостаточно товара на складе. Доступно: {product.stock}"
            )

        # Обновляем остатки
        updated_product = self._repo.update_stock(
            product_id=ProductId(product_id),
            quantity_delta=quantity_delta
        )

        # Отправляем событие product.stock_changed после успешного commit
        self._send_stock_changed_event(
            product_id=updated_product.id.value,
            sku=updated_product.sku,
            old_stock=old_stock,
            new_stock=updated_product.stock
        )

        # Преобразуем в DTO для ответа
        return ProductDetailOutDTO(
            id=updated_product.id.value,
            name=updated_product.name,
            slug=updated_product.slug,
            sku=updated_product.sku,
            barcode=updated_product.barcode,
            description=updated_product.description,
            price=updated_product.price.amount,
            sale_price=updated_product.sale_price.amount if updated_product.sale_price else None,
            cost_price=updated_product.cost_price.amount if updated_product.cost_price else None,
            stock=updated_product.stock,
            is_active=updated_product.is_active,
            category_id=updated_product.category_id.value,
            category_name=updated_product.category.name,
            brand_id=updated_product.brand_id.value if updated_product.brand_id else None,
            brand_name=updated_product.brand.name if updated_product.brand else None,
            attributes=updated_product.attributes,
            images=updated_product.images,
            created_at=updated_product.created_at,
            updated_at=updated_product.updated_at
        )

    def _send_stock_changed_event(
        self,
        product_id: int,
        sku: str,
        old_stock: int,
        new_stock: int
    ) -> None:
        """
        Отправляет событие product.stock_changed в Kafka согласно ТЗ.
        
        Событие отправляется через transaction.on_commit для гарантии
        отправки только после успешного сохранения в БД.
        
        Args:
            product_id: ID продукта
            sku: SKU продукта
            old_stock: Предыдущий остаток
            new_stock: Новый остаток
        """
        def send_event():
            try:
                # Создаем событие согласно структуре ТЗ
                event = create_product_stock_changed_event(
                    product_id=product_id,
                    sku=sku,
                    old_stock=old_stock,
                    new_stock=new_stock
                )

                # Отправляем в топик product_events
                topic = getattr(settings, 'KAFKA_TOPICS', {}).get('product_events', 'calliope.product.events')
                success = send_kafka_event(
                    topic=topic,
                    event=event,
                    key=f"product_{product_id}",
                    async_send=True
                )

                if success:
                    logger.info(
                        f"Product stock changed event sent successfully: "
                        f"product_id={product_id}, sku={sku}, "
                        f"old_stock={old_stock}, new_stock={new_stock}"
                    )
                else:
                    logger.error(
                        f"Failed to send product stock changed event: "
                        f"product_id={product_id}, sku={sku}"
                    )

            except Exception as e:
                logger.error(
                    f"Error sending product stock changed event: "
                    f"product_id={product_id}, sku={sku}, error={str(e)}"
                )

        # Отправляем событие только после успешного commit транзакции
        transaction.on_commit(send_event) 