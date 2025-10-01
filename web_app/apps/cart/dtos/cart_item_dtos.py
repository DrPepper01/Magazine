from pydantic import BaseModel, Field
from typing import Optional

__all__ = ["CartItemDTO"]


class CartItemDTO(BaseModel):
    """DTO для передачи данных позиции корзины на уровень представления."""
    id: int = Field(..., description="ID позиции корзины")
    product_id: Optional[int] = Field(None, description="ID товара (может быть None если товар удален)")
    quantity: int = Field(..., gt=0, description="Количество товара")
    price: float = Field(..., ge=0, description="Цена товара на момент добавления")
    is_product_available: bool = Field(True, description="Доступен ли товар в каталоге")

    class Config:
        from_attributes = True 