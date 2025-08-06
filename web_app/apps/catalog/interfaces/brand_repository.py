from typing import Protocol, List, Optional
from ..domain.entities import Brand, BrandId


class IBrandRepository(Protocol):
    """Интерфейс репозитория для работы с брендами"""
    
    def create(self, brand: Brand) -> Brand:
        """Создает новый бренд"""
        ...

    def update(self, brand: Brand) -> Brand:
        """Обновляет существующий бренд"""
        ...

    def delete(self, brand_id: BrandId) -> None:
        """Удаляет бренд"""
        ...

    def get_by_id(self, brand_id: BrandId) -> Optional[Brand]:
        """Получает бренд по ID"""
        ...

    def get_by_slug(self, slug: str) -> Optional[Brand]:
        """Получает бренд по slug"""
        ...

    def list_all(self) -> List[Brand]:
        """Получает список всех брендов"""
        ...

    def list_by_category(self, category_id: int) -> List[Brand]:
        """Получает список брендов в категории"""
        ...

    def exists(self, brand_id: BrandId) -> bool:
        """Проверяет существование бренда"""
        ... 