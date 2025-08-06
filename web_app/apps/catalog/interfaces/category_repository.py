from typing import Protocol, List, Optional
from ..domain.entities import Category, CategoryId


class ICategoryRepository(Protocol):
    """Интерфейс репозитория для работы с категориями"""
    
    def create(self, category: Category) -> Category:
        """Создает новую категорию"""
        ...

    def update(self, category: Category) -> Category:
        """Обновляет существующую категорию"""
        ...

    def delete(self, category_id: CategoryId) -> None:
        """Удаляет категорию"""
        ...

    def get_by_id(self, category_id: CategoryId) -> Optional[Category]:
        """Получает категорию по ID"""
        ...

    def get_by_slug(self, slug: str) -> Optional[Category]:
        """Получает категорию по slug"""
        ...

    def get_tree(self) -> List[Category]:
        """Получает дерево категорий"""
        ...

    def get_children(self, parent_id: CategoryId) -> List[Category]:
        """Получает дочерние категории"""
        ...

    def get_parent_chain(self, category_id: CategoryId) -> List[Category]:
        """Получает цепочку родительских категорий"""
        ...

    def list_active(self) -> List[Category]:
        """Получает список активных категорий"""
        ...

    def list_all(self) -> List[Category]:
        """Получает список всех категорий"""
        ...

    def exists(self, category_id: CategoryId) -> bool:
        """Проверяет существование категории"""
        ...

    def is_name_unique(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Проверяет уникальность имени категории"""
        ...

    def is_slug_unique(self, slug: str, exclude_id: Optional[int] = None) -> bool:
        """Проверяет уникальность slug категории"""
        ... 