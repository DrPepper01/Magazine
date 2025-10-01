from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional

from .cart_item_dtos import CartItemDTO

__all__ = ["CartDTO"]


class CartDTO(BaseModel):
    """DTO для передачи данных корзины на уровень представления."""
    id: int = Field(..., description="ID корзины")
    owner: Optional[int] = Field(None, description="ID владельца корзины")
    session_key: Optional[str] = Field(None, description="Ключ сессии")
    created_at: datetime = Field(..., description="Дата создания корзины")
    total_sum: float = Field(..., ge=0, description="Общая стоимость корзины")
    items: List[CartItemDTO] = Field(default_factory=list, description="Позиции в корзине")

    class Config:
        from_attributes = True 