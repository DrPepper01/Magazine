from typing import Protocol, List, Optional, Tuple
from decimal import Decimal
from ..domain.entities import Product, ProductId, CategoryId, BrandId
from ..dtos.filter_dtos import ProductFilterInDTO


class IProductRepository(Protocol):
    """Интерфейс репозитория для работы с продуктами"""
    
    def create(self, product: Product) -> Product:
        """Создает новый продукт"""
        ...

    def update(self, product: Product) -> Product:
        """Обновляет существующий продукт"""
        ...

    def delete(self, product_id: ProductId) -> None:
        """Удаляет продукт"""
        ...

    def get_by_id(self, product_id: ProductId) -> Optional[Product]:
        """Получает продукт по ID"""
        ...

    def get_by_slug(self, slug: str) -> Optional[Product]:
        """Получает продукт по slug"""
        ...

    def get_by_sku(self, sku: str) -> Optional[Product]:
        """Получает продукт по SKU"""
        ...

    def list_by_category(
        self, 
        category_id: CategoryId,
        include_children: bool = False
    ) -> List[Product]:
        """Получает список продуктов в категории"""
        ...

    def list_by_brand(self, brand_id: BrandId) -> List[Product]:
        """Получает список продуктов бренда"""
        ...

    def list_active(self) -> List[Product]:
        """Получает список активных продуктов"""
        ...

    def filter(
        self, 
        filter_dto: ProductFilterInDTO
    ) -> Tuple[List[Product], int]:
        """
        Фильтрует продукты по критериям
        Возвращает (список продуктов, общее количество)
        """
        ...

    def update_stock(
        self, 
        product_id: ProductId, 
        quantity_delta: int
    ) -> Product:
        """
        Обновляет остаток продукта
        quantity_delta: может быть положительным (приход) или отрицательным (расход)
        """
        ...

    def update_price(
        self, 
        product_id: ProductId,
        price: Decimal,
        sale_price: Optional[Decimal] = None
    ) -> Product:
        """Обновляет цены продукта"""
        ...

    def exists(self, product_id: ProductId) -> bool:
        """Проверяет существование продукта"""
        ...

    def is_sku_unique(self, sku: str, exclude_id: Optional[int] = None) -> bool:
        """Проверяет уникальность SKU"""
        ...

    def count_active_by_category(self, category_id: CategoryId) -> int:
        """Подсчитывает количество активных товаров в категории"""
        ... 