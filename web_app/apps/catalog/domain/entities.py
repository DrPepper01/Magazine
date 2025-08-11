from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from typing import List, Optional
from enum import Enum


@dataclass
class CategoryId:
    """Value Object для ID категории"""
    value: int

    def __post_init__(self):
        if not isinstance(self.value, int) or self.value <= 0:
            raise ValueError("ID категории должен быть положительным целым числом")


@dataclass
class Category:
    """Entity для категории товаров"""
    name: str
    slug: str
    description: str
    parent_id: Optional[CategoryId]
    is_active: bool
    position: int
    icon_url: Optional[str]
    id: Optional[CategoryId] = None
    parent: Optional['Category'] = None
    products_count: int = 0
    children_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        if not self.name:
            raise ValueError("Имя категории не может быть пустым")
        if not self.slug:
            raise ValueError("Slug категории не может быть пустым")


@dataclass
class BrandId:
    """Value Object для ID бренда"""
    value: int

    def __post_init__(self):
        if not isinstance(self.value, int) or self.value <= 0:
            raise ValueError("ID бренда должен быть положительным целым числом")


@dataclass
class Brand:
    """Entity для бренда"""
    id: BrandId
    name: str
    slug: str
    description: Optional[str]
    logo_url: Optional[str]

    def __post_init__(self):
        if not self.name:
            raise ValueError("Имя бренда не может быть пустым")
        if not self.slug:
            raise ValueError("Slug бренда не может быть пустым")


@dataclass
class ProductId:
    """Value Object для ID продукта"""
    value: int

    def __post_init__(self):
        if not isinstance(self.value, int) or self.value <= 0:
            raise ValueError("ID продукта должен быть положительным целым числом")


@dataclass
class ProductAttribute:
    """Value Object для атрибута продукта"""
    name: str
    value: str

    def __post_init__(self):
        if not self.name or not self.value:
            raise ValueError("Имя и значение атрибута не могут быть пустыми")


@dataclass
class ProductImage:
    """Entity для изображения продукта"""
    id: int
    url: str
    alt_text: str
    position: int
    is_primary: bool


@dataclass
class Money:
    """Value Object для денежных значений"""
    amount: Decimal
    currency: str = "KZT"  # По умолчанию используем тенге

    def __post_init__(self):
        if self.amount < 0:
            raise ValueError("Цена не может быть отрицательной")
        if not isinstance(self.amount, Decimal):
            self.amount = Decimal(str(self.amount))


@dataclass
class Product:
    """Aggregate Root для продукта"""
    name: str
    slug: str
    sku: str
    barcode: Optional[str]
    category_id: CategoryId
    brand_id: Optional[BrandId]
    description: str
    attributes: List[ProductAttribute]
    price: Money
    sale_price: Optional[Money]
    cost_price: Optional[Money]
    stock: int
    is_active: bool
    images: List[ProductImage] = None
    created_at: datetime = None
    updated_at: datetime = None
    id: Optional[ProductId] = None
    category: Optional[Category] = None
    brand: Optional[Brand] = None

    def __post_init__(self):
        if not self.name:
            raise ValueError("Имя продукта не может быть пустым")
        if not self.slug:
            raise ValueError("Slug продукта не может быть пустым")
        if not self.sku:
            raise ValueError("SKU не может быть пустым")
            
        # Автоматически конвертируем Decimal в Money если нужно
        if not isinstance(self.price, Money):
            self.price = Money(self.price)
        if self.sale_price and not isinstance(self.sale_price, Money):
            self.sale_price = Money(self.sale_price)
        if self.cost_price and not isinstance(self.cost_price, Money):
            self.cost_price = Money(self.cost_price)
            
        if self.price.amount <= 0:
            raise ValueError("Цена должна быть больше нуля")
        if self.stock < 0:
            raise ValueError("Остаток не может быть отрицательным")
        
        # Инициализируем списки если не переданы
        if self.images is None:
            self.images = []
        if self.attributes is None:
            self.attributes = []
        
        # Проверяем, что sale_price меньше обычной цены
        if self.sale_price and self.sale_price.amount >= self.price.amount:
            raise ValueError("Цена распродажи должна быть меньше обычной цены")
        
        # Проверяем, что cost_price меньше цены продажи
        if self.cost_price and self.cost_price.amount >= self.price.amount:
            raise ValueError("Себестоимость должна быть меньше цены продажи")

    def is_available(self) -> bool:
        """Проверка доступности товара"""
        return self.is_active and self.stock > 0

    def is_on_sale(self) -> bool:
        """Проверка наличия скидки"""
        return bool(self.sale_price)

    def get_current_price(self) -> Money:
        """Получение актуальной цены (с учетом скидки)"""
        return self.sale_price if self.sale_price else self.price

    def get_primary_image(self) -> Optional[ProductImage]:
        """Получение главного изображения"""
        for image in self.images:
            if image.is_primary:
                return image
        return self.images[0] if self.images else None

    def calculate_margin(self) -> Optional[Decimal]:
        """Расчет маржи"""
        if not self.cost_price:
            return None
        current_price = self.get_current_price()
        return ((current_price.amount - self.cost_price.amount) / 
                self.cost_price.amount * 100).quantize(Decimal('0.01')) 