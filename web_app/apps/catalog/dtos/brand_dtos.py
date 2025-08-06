from dataclasses import dataclass
from typing import Optional


@dataclass
class BrandListOutDTO:
    """DTO для отображения бренда в списке"""
    id: int
    name: str
    slug: str
    logo_url: Optional[str]
    products_count: int


@dataclass
class BrandDetailOutDTO:
    """DTO для детального отображения бренда"""
    id: int
    name: str
    slug: str
    description: Optional[str]
    logo_url: Optional[str]


@dataclass
class BrandCreateInDTO:
    """DTO для создания бренда"""
    name: str
    description: Optional[str] = None


@dataclass
class BrandUpdateInDTO:
    """DTO для обновления бренда"""
    name: Optional[str]
    description: Optional[str] 