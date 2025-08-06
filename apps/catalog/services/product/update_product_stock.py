from decimal import Decimal
from ...domain.entities import ProductId
from ...interfaces import IProductRepository
from ...dtos.product_dtos import ProductDetailOutDTO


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
        Обновляет остатки продукта
        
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