from typing import List, Dict, Optional, Any
from decimal import Decimal
from ...domain.entities import Product, ProductId, CategoryId, BrandId, Money
from ...interfaces import IProductRepository, ICategoryRepository
from ...dtos.product_dtos import ProductDetailOutDTO


class BulkOperationError(Exception):
    """Ошибка массовой операции"""
    pass


class BulkUpdateResult:
    """Результат массовой операции"""
    def __init__(self):
        self.successful: List[ProductDetailOutDTO] = []
        self.failed: List[Dict[str, Any]] = []
        self.total_processed: int = 0
        self.success_count: int = 0
        self.failure_count: int = 0

    def add_success(self, product: ProductDetailOutDTO):
        """Добавляет успешный результат"""
        self.successful.append(product)
        self.success_count += 1
        self.total_processed += 1

    def add_failure(self, product_id: int, error: str):
        """Добавляет неуспешный результат"""
        self.failed.append({
            'product_id': product_id,
            'error': error
        })
        self.failure_count += 1
        self.total_processed += 1

    def to_dict(self) -> Dict[str, Any]:
        """Преобразует результат в словарь"""
        return {
            'total_processed': self.total_processed,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'successful': self.successful,
            'failed': self.failed
        }


class BulkUpdateProductsService:
    """Use-case: Массовые операции с продуктами"""

    def __init__(self, product_repo: IProductRepository, category_repo: ICategoryRepository):
        self._product_repo = product_repo
        self._category_repo = category_repo

    def bulk_update_prices(
        self,
        updates: List[Dict[str, Any]],
        fail_fast: bool = False
    ) -> BulkUpdateResult:
        """
        Массовое обновление цен продуктов
        
        Args:
            updates: Список обновлений вида [{"id": 1, "price": 100, "sale_price": 80}, ...]
            fail_fast: Прекратить при первой ошибке
        """
        result = BulkUpdateResult()

        for update in updates:
            product_id = update.get('id')
            if not product_id:
                result.add_failure(0, "ID продукта не указан")
                if fail_fast:
                    break
                continue

            try:
                # Получаем продукт
                product = self._product_repo.get_by_id(ProductId(product_id))
                if not product:
                    result.add_failure(product_id, f"Продукт с ID {product_id} не найден")
                    if fail_fast:
                        break
                    continue

                # Обновляем цены
                new_price = update.get('price', product.price.amount)
                new_sale_price = update.get('sale_price')
                new_cost_price = update.get('cost_price')

                # Валидируем цены
                self._validate_prices(new_price, new_sale_price, new_cost_price)

                # Создаем обновленный продукт
                updated_product = Product(
                    id=product.id,
                    name=product.name,
                    slug=product.slug,
                    sku=product.sku,
                    barcode=product.barcode,
                    category_id=product.category_id,
                    brand_id=product.brand_id,
                    description=product.description,
                    price=Money(new_price),
                    sale_price=Money(new_sale_price) if new_sale_price is not None else None,
                    cost_price=Money(new_cost_price) if new_cost_price is not None else product.cost_price,
                    stock=product.stock,
                    attributes=product.attributes,
                    is_active=product.is_active
                )

                # Сохраняем
                saved_product = self._product_repo.update(updated_product)
                product_dto = self._product_to_dto(saved_product)
                result.add_success(product_dto)

            except Exception as e:
                result.add_failure(product_id, str(e))
                if fail_fast:
                    break

        return result

    def bulk_update_categories(
        self,
        updates: List[Dict[str, Any]],
        fail_fast: bool = False
    ) -> BulkUpdateResult:
        """
        Массовое изменение категорий продуктов
        
        Args:
            updates: Список обновлений вида [{"id": 1, "category_id": 5}, ...]
            fail_fast: Прекратить при первой ошибке
        """
        result = BulkUpdateResult()

        for update in updates:
            product_id = update.get('id')
            new_category_id = update.get('category_id')

            if not product_id or not new_category_id:
                result.add_failure(product_id or 0, "ID продукта или категории не указан")
                if fail_fast:
                    break
                continue

            try:
                # Получаем продукт
                product = self._product_repo.get_by_id(ProductId(product_id))
                if not product:
                    result.add_failure(product_id, f"Продукт с ID {product_id} не найден")
                    if fail_fast:
                        break
                    continue

                # Проверяем категорию
                category = self._category_repo.get_by_id(CategoryId(new_category_id))
                if not category:
                    result.add_failure(product_id, f"Категория с ID {new_category_id} не найдена")
                    if fail_fast:
                        break
                    continue

                if not category.is_active:
                    result.add_failure(product_id, f"Категория '{category.name}' неактивна")
                    if fail_fast:
                        break
                    continue

                # Обновляем категорию
                updated_product = Product(
                    id=product.id,
                    name=product.name,
                    slug=product.slug,
                    sku=product.sku,
                    barcode=product.barcode,
                    category_id=CategoryId(new_category_id),
                    brand_id=product.brand_id,
                    description=product.description,
                    price=product.price,
                    sale_price=product.sale_price,
                    cost_price=product.cost_price,
                    stock=product.stock,
                    attributes=product.attributes,
                    is_active=product.is_active
                )

                # Сохраняем
                saved_product = self._product_repo.update(updated_product)
                product_dto = self._product_to_dto(saved_product)
                result.add_success(product_dto)

            except Exception as e:
                result.add_failure(product_id, str(e))
                if fail_fast:
                    break

        return result

    def bulk_update_stock(
        self,
        updates: List[Dict[str, Any]],
        fail_fast: bool = False
    ) -> BulkUpdateResult:
        """
        Массовое обновление остатков
        
        Args:
            updates: Список обновлений вида [{"id": 1, "stock": 100}, {"id": 2, "stock_delta": -5}, ...]
            fail_fast: Прекратить при первой ошибке
        """
        result = BulkUpdateResult()

        for update in updates:
            product_id = update.get('id')
            new_stock = update.get('stock')
            stock_delta = update.get('stock_delta')

            if not product_id or (new_stock is None and stock_delta is None):
                result.add_failure(product_id or 0, "ID продукта или новое значение stock не указано")
                if fail_fast:
                    break
                continue

            try:
                # Получаем продукт
                product = self._product_repo.get_by_id(ProductId(product_id))
                if not product:
                    result.add_failure(product_id, f"Продукт с ID {product_id} не найден")
                    if fail_fast:
                        break
                    continue

                # Определяем новый остаток
                if new_stock is not None:
                    final_stock = new_stock
                else:
                    final_stock = product.stock + stock_delta

                # Проверяем что остаток не отрицательный
                if final_stock < 0:
                    result.add_failure(product_id, f"Остаток не может быть отрицательным: {final_stock}")
                    if fail_fast:
                        break
                    continue

                # Обновляем остаток
                updated_product = self._product_repo.update_stock(
                    product_id=ProductId(product_id),
                    quantity_delta=final_stock - product.stock
                )

                product_dto = self._product_to_dto(updated_product)
                result.add_success(product_dto)

            except Exception as e:
                result.add_failure(product_id, str(e))
                if fail_fast:
                    break

        return result

    def bulk_deactivate(
        self,
        product_ids: List[int],
        force: bool = False,
        reason: Optional[str] = None
    ) -> BulkUpdateResult:
        """
        Массовая деактивация продуктов
        """
        result = BulkUpdateResult()

        for product_id in product_ids:
            try:
                # Получаем продукт
                product = self._product_repo.get_by_id(ProductId(product_id))
                if not product:
                    result.add_failure(product_id, f"Продукт с ID {product_id} не найден")
                    continue

                if not product.is_active:
                    # Продукт уже неактивен
                    product_dto = self._product_to_dto(product)
                    result.add_success(product_dto)
                    continue

                # Деактивируем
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
                    is_active=False
                )

                # Сохраняем
                saved_product = self._product_repo.update(deactivated_product)
                product_dto = self._product_to_dto(saved_product)
                result.add_success(product_dto)

            except Exception as e:
                result.add_failure(product_id, str(e))

        return result

    def _validate_prices(self, price: Decimal, sale_price: Optional[Decimal], cost_price: Optional[Decimal]):
        """Валидирует цены"""
        if price <= 0:
            raise ValueError("Цена должна быть больше 0")
        
        if sale_price is not None:
            if sale_price <= 0:
                raise ValueError("Цена со скидкой должна быть больше 0")
            if sale_price >= price:
                raise ValueError("Цена со скидкой должна быть меньше обычной цены")
        
        if cost_price is not None:
            if cost_price < 0:
                raise ValueError("Себестоимость не может быть отрицательной")
            if cost_price >= price:
                raise ValueError("Себестоимость должна быть меньше цены продажи")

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
            category_name=product.category.name,
            brand_id=product.brand_id.value if product.brand_id else None,
            brand_name=product.brand.name if product.brand else None,
            attributes=product.attributes,
            images=product.images,
            created_at=product.created_at,
            updated_at=product.updated_at
        ) 