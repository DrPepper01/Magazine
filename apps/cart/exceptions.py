class CartBusinessError(Exception):
    """Базовый класс для бизнес-исключений корзины"""
    pass

class ProductNotFoundError(CartBusinessError):
    """Товар не найден"""
    pass

class ProductNotAvailableError(CartBusinessError):
    """Товар недоступен (неактивен)"""
    pass

class InsufficientStockError(CartBusinessError):
    """Недостаточно товара на складе"""
    pass

class MaxItemQuantityError(CartBusinessError):
    """Превышено максимальное количество товара"""
    pass 