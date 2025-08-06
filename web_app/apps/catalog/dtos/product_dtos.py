from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional
from datetime import datetime


@dataclass
class ProductAttributeDTO:
    """DTO для атрибута продукта"""
    name: str
    value: str


@dataclass
class ProductImageDTO:
    """DTO для изображения продукта"""
    id: int
    url: str
    alt_text: str
    position: int
    is_primary: bool


@dataclass
class ProductListOutDTO:
    """DTO для отображения продукта в списке"""
    id: int
    name: str
    slug: str
    sku: str
    price: float
    sale_price: Optional[float]
    stock: int
    is_active: bool
    primary_image: Optional[str]
    category_name: str
    brand_name: Optional[str]


@dataclass
class ProductDetailOutDTO:
    """DTO для детального отображения продукта"""
    id: int
    name: str
    slug: str
    sku: str
    barcode: Optional[str]
    description: str
    price: float
    sale_price: Optional[float]
    cost_price: Optional[float]
    stock: int
    is_active: bool
    category_id: int
    category_name: str
    brand_id: Optional[int]
    brand_name: Optional[str]
    attributes: List[dict]
    images: List[dict]
    created_at: datetime
    updated_at: datetime


@dataclass
class ProductCreateInDTO:
    """DTO для создания продукта"""
    name: str
    sku: str
    category_id: int
    price: float
    stock: int = 0
    slug: Optional[str] = None
    barcode: Optional[str] = None
    description: str = ""
    brand_id: Optional[int] = None
    sale_price: Optional[float] = None
    cost_price: Optional[float] = None
    attributes: List[dict] = None
    is_active: bool = True

    def __post_init__(self):
        if self.attributes is None:
            self.attributes = []


@dataclass  
class ProductUpdateInDTO:
    """DTO для обновления продукта"""
    name: Optional[str] = None
    slug: Optional[str] = None
    sku: Optional[str] = None
    barcode: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None
    brand_id: Optional[int] = None
    price: Optional[float] = None
    sale_price: Optional[float] = None
    cost_price: Optional[float] = None
    stock: Optional[int] = None
    attributes: Optional[List[dict]] = None
    is_active: Optional[bool] = None 