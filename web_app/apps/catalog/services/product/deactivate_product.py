from typing import List, Optional
from ...domain.entities import Product, ProductId, CategoryId
from ...interfaces import IProductRepository
from ...dtos.product_dtos import ProductDetailOutDTO


class ProductNotFoundError(Exception):
    """Продукт не найден"""
    pass


class ProductHasActiveReferencesError(Exception):
    """Продукт имеет активные ссылки"""
    pass


class DeactivateProductService:
    """Use-case: Деактивация продуктов"""

    def __init__(self, product_repo: IProductRepository):
        self._repo = product_repo

    def execute(
        self,
        product_id: int,
        force: bool = False,
        reason: Optional[str] = None
    ) -> ProductDetailOutDTO:
        """
        Деактивирует продукт
        
        Args:
            product_id: ID продукта для деактивации
            force: Принудительно деактивировать даже если есть активные ссылки
            reason: Причина деактивации
            
        Raises:
            ProductNotFoundError: Если продукт не найден
            ProductHasActiveReferencesError: Если есть активные ссылки (при force=False)
        """
        # Получаем продукт
        product = self._repo.get_by_id(ProductId(product_id))
        if not product:
            raise ProductNotFoundError(f"Продукт с ID {product_id} не найден")

        # Если продукт уже неактивен, просто возвращаем его
        if not product.is_active:
            return self._product_to_dto(product)

        # Проверяем активные ссылки если не принудительная деактивация
        if not force:
            active_references = self._check_active_references(product_id)
            if active_references:
                raise ProductHasActiveReferencesError(
                    f"Продукт '{product.name}' нельзя деактивировать: {', '.join(active_references)}. "
                    f"Используйте force=True для принудительной деактивации"
                )

        # Создаем неактивную версию продукта
        deactivated_product = Product(
            id=product.id,
            name=product.name,
            slug=product.slug,
            sku=product.sku,
            barcode=product.barcode,
            category_id=product.category_id,
            brand_id=product.brand_id,
            description=product.description,
            price=product.price,
            sale_price=product.sale_price,
            cost_price=product.cost_price,
            stock=product.stock,
            attributes=product.attributes,
            is_active=False  # Деактивируем
        )

        # Сохраняем
        updated_product = self._repo.update(deactivated_product)

        return self._product_to_dto(updated_product)

    def bulk_deactivate(
        self,
        product_ids: List[int],
        force: bool = False,
        reason: Optional[str] = None
    ) -> List[ProductDetailOutDTO]:
        """
        Массовая деактивация продуктов
        
        Args:
            product_ids: Список ID продуктов
            force: Принудительно деактивировать
            reason: Причина деактивации
        """
        results = []
        errors = []

        for product_id in product_ids:
            try:
                result = self.execute(product_id, force, reason)
                results.append(result)
            except (ProductNotFoundError, ProductHasActiveReferencesError) as e:
                errors.append(f"ID {product_id}: {str(e)}")

        if errors and not force:
            raise ProductHasActiveReferencesError(
                f"Не удалось деактивировать некоторые продукты: {'; '.join(errors)}"
            )

        return results

    def deactivate_by_category(
        self,
        category_id: int,
        force: bool = False,
        reason: Optional[str] = None
    ) -> List[ProductDetailOutDTO]:
        """
        Деактивирует все продукты в категории
        
        Args:
            category_id: ID категории
            force: Принудительно деактивировать
            reason: Причина деактивации
        """
        # Получаем все продукты в категории
        products = self._repo.list_by_category(CategoryId(category_id))
        product_ids = [p.id.value for p in products if p.is_active]

        if not product_ids:
            return []

        return self.bulk_deactivate(product_ids, force, reason)

    def deactivate_out_of_stock(
        self,
        days_out_of_stock: int = 30,
        force: bool = True
    ) -> List[ProductDetailOutDTO]:
        """
        Деактивирует товары, которые долго отсутствуют на складе
        
        Args:
            days_out_of_stock: Количество дней отсутствия на складе
            force: Принудительная деактивация
        """
        # Получаем все активные продукты без остатков
        # TODO: Добавить метод в репозиторий для поиска по дате последнего поступления
        all_products = self._repo.list_active()
        out_of_stock_products = [p for p in all_products if p.stock == 0]
        
        product_ids = [p.id.value for p in out_of_stock_products]

        if not product_ids:
            return []

        return self.bulk_deactivate(
            product_ids, 
            force, 
            f"Автоматическая деактивация: отсутствие на складе более {days_out_of_stock} дней"
        )

    def _check_active_references(self, product_id: int) -> List[str]:
        """
        Проверяет наличие активных ссылок на продукт
        
        Returns:
            Список описаний активных ссылок
        """
        references = []

        # TODO: Проверить наличие в активных корзинах
        # cart_count = CartItem.objects.filter(product_id=product_id).count()
        # if cart_count > 0:
        #     references.append(f"в {cart_count} корзинах")

        # TODO: Проверить наличие в незавершенных заказах
        # order_count = OrderItem.objects.filter(
        #     product_id=product_id,
        #     order__status__in=['pending', 'processing']
        # ).count()
        # if order_count > 0:
        #     references.append(f"в {order_count} активных заказах")

        # Пока возвращаем пустой список
        return references

    def _product_to_dto(self, product: Product) -> ProductDetailOutDTO:
        """Преобразует доменную сущность в DTO"""
        return ProductDetailOutDTO(
            id=product.id.value,
            name=product.name,
            slug=product.slug,
            sku=product.sku,
            barcode=product.barcode,
            description=product.description,
            price=product.price.amount,
            sale_price=product.sale_price.amount if product.sale_price else None,
            cost_price=product.cost_price.amount if product.cost_price else None,
            stock=product.stock,
            is_active=product.is_active,
            category_id=product.category_id.value,
            category_name=product.category.name if product.category else None,
            brand_id=product.brand_id.value if product.brand_id else None,
            brand_name=product.brand.name if product.brand else None,
            attributes=product.attributes,
            images=product.images,
            created_at=product.created_at,
            updated_at=product.updated_at
        ) 