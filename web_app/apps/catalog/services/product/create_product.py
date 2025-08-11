from typing import Optional
from ...domain.entities import Product, CategoryId, BrandId
from ...interfaces import IProductRepository, ICategoryRepository
from ...dtos.product_dtos import ProductCreateInDTO, ProductDetailOutDTO
from django.utils.text import slugify


class ProductAlreadyExistsError(Exception):
    """Продукт с таким SKU уже существует"""
    pass


class CategoryNotAvailableError(Exception):
    """Категория недоступна для назначения продукту"""
    pass


class InvalidPriceError(Exception):
    """Некорректные цены"""
    pass


class CreateProductService:
    """Use-case: Создание нового продукта"""

    def __init__(self, product_repo: IProductRepository, category_repo: ICategoryRepository):
        self._product_repo = product_repo
        self._category_repo = category_repo

    def execute(self, dto: ProductCreateInDTO) -> ProductDetailOutDTO:
        """
        Создает новый продукт
        
        Raises:
            ProductAlreadyExistsError: Если продукт с таким SKU уже существует
            CategoryNotAvailableError: Если категория неактивна
            InvalidPriceError: Если цены некорректны
        """
        # Проверяем уникальность SKU
        if not self._product_repo.is_sku_unique(dto.sku):
            raise ProductAlreadyExistsError(f"Продукт с SKU '{dto.sku}' уже существует")

        # Проверяем доступность категории
        category = self._category_repo.get_by_id(CategoryId(dto.category_id))
        if not category:
            raise CategoryNotAvailableError(f"Категория с ID {dto.category_id} не найдена")
        if not category.is_active:
            raise CategoryNotAvailableError(f"Категория '{category.name}' неактивна")

        # Валидация цен
        self._validate_prices(dto.price, dto.sale_price, dto.cost_price)

        # Генерируем slug если не указан
        slug = dto.slug or slugify(dto.name)

        # Создаем доменную сущность из DTO
        product = Product(
            name=dto.name,
            slug=slug,
            sku=dto.sku,
            barcode=dto.barcode,
            description=dto.description,
            category_id=CategoryId(dto.category_id),
            brand_id=BrandId(dto.brand_id) if dto.brand_id else None,
            price=dto.price,
            sale_price=dto.sale_price,
            cost_price=dto.cost_price,
            stock=dto.stock,
            attributes=dto.attributes,
            is_active=dto.is_active
        )

        # Сохраняем через репозиторий
        created_product = self._product_repo.create(product)

        # Преобразуем обратно в DTO для ответа
        return ProductDetailOutDTO(
            id=created_product.id.value,
            name=created_product.name,
            slug=created_product.slug,
            sku=created_product.sku,
            barcode=created_product.barcode,
            description=created_product.description,
            price=created_product.price.amount,
            sale_price=created_product.sale_price.amount if created_product.sale_price else None,
            cost_price=created_product.cost_price.amount if created_product.cost_price else None,
            stock=created_product.stock,
            is_active=created_product.is_active,
            category_id=created_product.category_id.value,
            category_name=category.name,  # Используем сохраненную категорию
            brand_id=None,
            brand_name=None,
            attributes=created_product.attributes,
            images=created_product.images,
            created_at=created_product.created_at,
            updated_at=created_product.updated_at
        )

    def _validate_prices(self, price, sale_price=None, cost_price=None):
        """Валидирует цены продукта"""
        from ...domain.entities import Money
        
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