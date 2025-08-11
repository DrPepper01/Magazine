from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime


@dataclass
class CategoryListOutDTO:
    """DTO для отображения категории в списке"""
    id: int
    name: str
    slug: str
    icon_url: Optional[str]
    is_active: bool
    position: int
    products_count: int


@dataclass
class CategoryDetailOutDTO:
    """DTO для детального отображения категории"""
    id: int
    name: str
    slug: str
    description: str
    parent_id: Optional[int]
    parent_name: Optional[str]
    is_active: bool
    position: int
    icon_url: Optional[str]
    children_count: int
    products_count: int
    created_at: datetime
    updated_at: datetime


@dataclass
class CategoryTreeOutDTO:
    """DTO для дерева категорий с вложенными детьми"""
    id: int
    name: str
    slug: str
    description: str
    parent_id: Optional[int]
    is_active: bool
    position: int
    icon_url: Optional[str]
    children_count: int
    products_count: int
    total_products_count: int  # Включая товары из подкатегорий
    depth: int
    children: List['CategoryTreeOutDTO']
    items: List['CategoryTreeOutDTO']  # Алиас для children
    created_at: datetime
    updated_at: datetime


@dataclass
class CategoryCreateInDTO:
    """DTO для создания категории"""
    name: str
    slug: Optional[str] = None
    description: str = ""
    parent_id: Optional[int] = None
    position: int = 0
    is_active: bool = True
    icon_url: Optional[str] = None


@dataclass
class CategoryUpdateInDTO:
    """DTO для обновления категории"""
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    parent_id: Optional[int] = None
    position: Optional[int] = None
    is_active: Optional[bool] = None
    icon_url: Optional[str] = None 