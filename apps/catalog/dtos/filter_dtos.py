from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional
from .product_dtos import ProductListOutDTO


@dataclass
class ProductFilterInDTO:
    """DTO для фильтрации продуктов"""
    category_id: Optional[int] = None
    brand_id: Optional[int] = None
    price_min: Optional[Decimal] = None
    price_max: Optional[Decimal] = None
    min_price: Optional[Decimal] = None  # Алиас для price_min
    max_price: Optional[Decimal] = None  # Алиас для price_max
    in_stock: Optional[bool] = None
    is_active: Optional[bool] = None
    search_query: Optional[str] = None
    name: Optional[str] = None
    sort_by: str = 'name'  # name, -name, price, -price, created_at, -created_at
    ordering: str = 'name'  # Алиас для sort_by
    page: int = 1
    per_page: int = 20


@dataclass
class PaginatedProductListOutDTO:
    """DTO для пагинированного списка продуктов"""
    items: List[ProductListOutDTO]
    total_items: int
    page: int
    per_page: int
    total_pages: int 