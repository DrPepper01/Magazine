from decimal import Decimal
from typing import Optional
from ...domain.entities import Product, ProductId, Money
from ...interfaces import IProductRepository, ICategoryRepository
from ...dtos.product_dtos import ProductDetailOutDTO


class ProductNotFoundError(Exception):
    """Продукт не найден"""
    pass


class InvalidPriceError(Exception):
    """Некорректные цены"""
    pass


class UpdateProductPriceService:
    """Use-case: Обновление цен продукта"""

    def __init__(self, product_repo: IProductRepository, category_repo: ICategoryRepository):
        self._repo = product_repo
        self._category_repo = category_repo

    def execute(
        self,
        product_id: int,
        price: Optional[Money] = None,
        sale_price: Optional[Money] = None,
        cost_price: Optional[Money] = None
    ) -> ProductDetailOutDTO:
        """
        Обновляет цены продукта
        
        Args:
            product_id: ID продукта
            price: Новая основная цена
            sale_price: Новая цена со скидкой
            cost_price: Новая себестоимость
            
        Raises:
            ProductNotFoundError: Если продукт не найден
            InvalidPriceError: Если цены некорректны
        """
        # Получаем существующий продукт
        product = self._repo.get_by_id(ProductId(product_id))
        if not product:
            raise ProductNotFoundError(f"Продукт с ID {product_id} не найден")

        # Определяем новые цены
        new_price = price if price is not None else product.price
        new_sale_price = sale_price if sale_price is not None else product.sale_price
        new_cost_price = cost_price if cost_price is not None else product.cost_price

        # Валидируем цены
        self._validate_prices(new_price, new_sale_price, new_cost_price)

        # Создаем обновленную доменную сущность
        updated_product = Product(
            id=product.id,
            name=product.name,
            slug=product.slug,
            sku=product.sku,
            barcode=product.barcode,
            category_id=product.category_id,
            brand_id=product.brand_id,
            description=product.description,
            price=new_price,
            sale_price=new_sale_price,
            cost_price=new_cost_price,
            stock=product.stock,
            attributes=product.attributes,
            is_active=product.is_active
        )

        # Сохраняем через репозиторий
        saved_product = self._repo.update(updated_product)

        # Получаем имя категории
        category = self._category_repo.get_by_id(saved_product.category_id)
        category_name = category.name if category else None

        # Преобразуем в DTO для ответа
        return ProductDetailOutDTO(
            id=saved_product.id.value,
            name=saved_product.name,
            slug=saved_product.slug,
            sku=saved_product.sku,
            barcode=saved_product.barcode,
            description=saved_product.description,
            price=saved_product.price.amount,
            sale_price=saved_product.sale_price.amount if saved_product.sale_price else None,
            cost_price=saved_product.cost_price.amount if saved_product.cost_price else None,
            stock=saved_product.stock,
            is_active=saved_product.is_active,
            category_id=saved_product.category_id.value,
            category_name=category_name,
            brand_id=saved_product.brand_id.value if saved_product.brand_id else None,
            brand_name=None,  # У нас пока нет работы с брендами
            attributes=saved_product.attributes,
            images=saved_product.images,
            created_at=saved_product.created_at,
            updated_at=saved_product.updated_at
        )

    def update_price_with_margin(
        self,
        product_id: int,
        cost_price: Money,
        margin_percent: Decimal
    ) -> ProductDetailOutDTO:
        """
        Обновляет цену на основе себестоимости и маржи
        
        Args:
            product_id: ID продукта
            cost_price: Себестоимость
            margin_percent: Процент маржи (например, 30 = 30%)
        """
        if margin_percent < 0:
            raise InvalidPriceError("Процент маржи не может быть отрицательным")

        # Рассчитываем цену на основе маржи
        new_price = Money(cost_price.amount * (1 + margin_percent / 100))

        return self.execute(
            product_id=product_id,
            price=new_price,
            cost_price=cost_price
        )

    def apply_discount(
        self,
        product_id: int,
        discount_percent: Decimal
    ) -> ProductDetailOutDTO:
        """
        Применяет скидку к продукту
        
        Args:
            product_id: ID продукта
            discount_percent: Процент скидки (например, 15 = 15%)
        """
        if discount_percent < 0 or discount_percent > 100:
            raise InvalidPriceError("Процент скидки должен быть от 0 до 100")

        # Получаем продукт
        product = self._repo.get_by_id(ProductId(product_id))
        if not product:
            raise ProductNotFoundError(f"Продукт с ID {product_id} не найден")

        # Рассчитываем цену со скидкой
        sale_price = Money(product.price.amount * (1 - discount_percent / 100))

        return self.execute(
            product_id=product_id,
            sale_price=sale_price
        )

    def remove_discount(self, product_id: int) -> ProductDetailOutDTO:
        """
        Убирает скидку с продукта
        """
        return self.execute(
            product_id=product_id,
            sale_price=None
        )

    def _validate_prices(self, price: Money, sale_price: Optional[Money], cost_price: Optional[Money]):
        """Валидирует цены продукта"""
        if not isinstance(price, Money):
            price = Money(price)
        if not isinstance(sale_price, (Money, type(None))):
            sale_price = Money(sale_price)
        if not isinstance(cost_price, (Money, type(None))):
            cost_price = Money(cost_price)

        if price.amount <= 0:
            raise InvalidPriceError("Цена должна быть больше 0")
        
        if sale_price is not None:
            if sale_price.amount <= 0:
                raise InvalidPriceError("Цена со скидкой должна быть больше 0")
            if sale_price.amount >= price.amount:
                raise InvalidPriceError("Цена со скидкой должна быть меньше обычной цены")
        
        if cost_price is not None:
            if cost_price.amount < 0:
                raise InvalidPriceError("Себестоимость не может быть отрицательной")
            if cost_price.amount >= price.amount:
                raise InvalidPriceError("Себестоимость должна быть меньше цены продажи") 