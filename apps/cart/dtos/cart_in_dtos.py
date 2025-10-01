from pydantic import BaseModel, Field, validator
from typing import Optional

__all__ = [
    "AddItemInDTO",
    "UpdateItemInDTO", 
    "RemoveItemInDTO",
    "GetCartInDTO",
]


# ─── Inbound DTOs (Pydantic) ──────────────────────────────────────────────────

class AddItemInDTO(BaseModel):
    """DTO для добавления товара в корзину.
    
    Единый источник правды для валидации входных данных.
    """
    cart_id: Optional[int] = Field(None, description="ID корзины (если уже создана)")
    product_id: int = Field(..., gt=0, description="ID товара")
    quantity: int = Field(1, gt=0, le=10, description="Количество товара")
    session_key: Optional[str] = Field(None, description="Ключ сессии для анонимных корзин")
    user_id: Optional[int] = Field(None, description="ID пользователя")

    @validator('cart_id')
    def validate_cart_id(cls, v):
        if v is not None and v <= 0:
            raise ValueError('cart_id должен быть положительным числом')
        return v

    @validator('user_id')
    def validate_user_id(cls, v):
        if v is not None and v <= 0:
            raise ValueError('user_id должен быть положительным числом')
        return v

    class Config:
        frozen = True


class UpdateItemInDTO(BaseModel):
    """DTO для обновления количества товара в корзине."""
    cart_id: int = Field(..., gt=0, description="ID корзины")
    product_id: int = Field(..., gt=0, description="ID товара")
    quantity: int = Field(..., gt=0, le=10, description="Новое количество товара")

    class Config:
        frozen = True


class RemoveItemInDTO(BaseModel):
    """DTO для удаления товара из корзины."""
    cart_id: int = Field(..., gt=0, description="ID корзины")
    product_id: int = Field(..., gt=0, description="ID товара")

    class Config:
        frozen = True


class GetCartInDTO(BaseModel):
    """DTO для получения корзины."""
    cart_id: Optional[int] = Field(None, description="ID корзины")
    user_id: Optional[int] = Field(None, description="ID пользователя")
    session_key: Optional[str] = Field(None, description="Ключ сессии")

    @validator('cart_id')
    def validate_cart_id(cls, v):
        if v is not None and v <= 0:
            raise ValueError('cart_id должен быть положительным числом')
        return v

    @validator('user_id')
    def validate_user_id(cls, v):
        if v is not None and v <= 0:
            raise ValueError('user_id должен быть положительным числом')
        return v

    class Config:
        frozen = True 