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
    in_stock: Optional[bool] = None
    is_active: Optional[bool] = None
    search_query: Optional[str] = None
    sort_by: str = 'name'  # name, -name, price, -price, created_at, -created_at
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