from typing import Optional, Set
from ...domain.entities import Category, CategoryId
from ...interfaces import ICategoryRepository
from ...dtos.category_dtos import CategoryDetailOutDTO


class CategoryNotFoundError(Exception):
    """Категория не найдена"""
    pass


class CircularReferenceError(Exception):
    """Обнаружена циклическая ссылка в иерархии категорий"""
    pass


class MoveCategoryService:
    """Use-case: Перемещение категории в иерархии"""

    def __init__(self, category_repo: ICategoryRepository):
        self._repo = category_repo

    def execute(
        self, 
        category_id: int, 
        new_parent_id: Optional[int],
        new_position: Optional[int] = None
    ) -> CategoryDetailOutDTO:
        """
        Перемещает категорию в новое место в иерархии
        
        Args:
            category_id: ID перемещаемой категории
            new_parent_id: ID нового родителя (None = в корень)
            new_position: Новая позиция (None = в конец списка)
            
        Raises:
            CategoryNotFoundError: Если категория не найдена
            CircularReferenceError: Если возникает циклическая ссылка
        """
        # Получаем перемещаемую категорию
        category = self._repo.get_by_id(CategoryId(category_id))
        if not category:
            raise CategoryNotFoundError(f"Категория с ID {category_id} не найдена")

        # Проверяем новую родительскую категорию
        if new_parent_id:
            new_parent = self._repo.get_by_id(CategoryId(new_parent_id))
            if not new_parent:
                raise CategoryNotFoundError(f"Родительская категория с ID {new_parent_id} не найдена")
            
            # Проверяем что новый родитель активен
            if not new_parent.is_active:
                raise CategoryNotFoundError("Нельзя переместить в неактивную категорию")
            
            # Проверяем циклические ссылки
            if self._would_create_cycle(category_id, new_parent_id):
                raise CircularReferenceError("Операция создаст циклическую ссылку в иерархии категорий")

        # Определяем новую позицию если не указана
        if new_position is None:
            new_position = self._get_next_position(new_parent_id)

        # Создаем обновленную версию категории
        updated_category = Category(
            id=category.id,
            name=category.name,
            slug=category.slug,
            description=category.description,
            parent_id=CategoryId(new_parent_id) if new_parent_id else None,
            is_active=category.is_active,
            position=new_position,
            icon_url=category.icon_url
        )

        # Сохраняем изменения
        saved_category = self._repo.update(updated_category)

        # Преобразуем в DTO для ответа
        return CategoryDetailOutDTO(
            id=saved_category.id.value,
            name=saved_category.name,
            slug=saved_category.slug,
            description=saved_category.description,
            parent_id=saved_category.parent_id.value if saved_category.parent_id else None,
            parent_name=saved_category.parent.name if saved_category.parent else None,
            is_active=saved_category.is_active,
            position=saved_category.position,
            icon_url=saved_category.icon_url,
            children_count=saved_category.children_count,
            products_count=saved_category.products_count,
            created_at=saved_category.created_at,
            updated_at=saved_category.updated_at
        )

    def reorder_siblings(
        self, 
        parent_id: Optional[int], 
        ordered_category_ids: list[int]
    ) -> list[CategoryDetailOutDTO]:
        """
        Переупорядочивает дочерние категории в указанном порядке
        
        Args:
            parent_id: ID родительской категории (None = корневые)
            ordered_category_ids: Список ID категорий в желаемом порядке
        """
        # Получаем дочерние категории для проверки
        parent_category_id = CategoryId(parent_id) if parent_id else None
        siblings = self._repo.get_children(parent_category_id) if parent_category_id else self._get_root_categories()

        # Проверяем что все указанные ID принадлежат этому уровню
        sibling_ids = {cat.id.value for cat in siblings}
        for cat_id in ordered_category_ids:
            if cat_id not in sibling_ids:
                raise CategoryNotFoundError(f"Категория {cat_id} не является дочерней для родителя {parent_id}")

        # Обновляем позиции
        updated_categories = []
        for position, category_id in enumerate(ordered_category_ids):
            category = self._repo.get_by_id(CategoryId(category_id))
            if category:
                updated_category = Category(
                    id=category.id,
                    name=category.name,
                    slug=category.slug,
                    description=category.description,
                    parent_id=category.parent_id,
                    is_active=category.is_active,
                    position=position,
                    icon_url=category.icon_url
                )
                saved_category = self._repo.update(updated_category)
                
                updated_categories.append(CategoryDetailOutDTO(
                    id=saved_category.id.value,
                    name=saved_category.name,
                    slug=saved_category.slug,
                    description=saved_category.description,
                    parent_id=saved_category.parent_id.value if saved_category.parent_id else None,
                    parent_name=saved_category.parent.name if saved_category.parent else None,
                    is_active=saved_category.is_active,
                    position=saved_category.position,
                    icon_url=saved_category.icon_url,
                    children_count=saved_category.children_count,
                    products_count=saved_category.products_count,
                    created_at=saved_category.created_at,
                    updated_at=saved_category.updated_at
                ))

        return updated_categories

    def _would_create_cycle(self, category_id: int, new_parent_id: int) -> bool:
        """
        Проверяет, создаст ли назначение нового родителя циклическую ссылку
        """
        if category_id == new_parent_id:
            return True
        
        # Получаем всех потомков текущей категории
        descendants = self._get_all_descendants(category_id)
        
        # Если новый родитель является потомком текущей категории, это создаст цикл
        return new_parent_id in descendants

    def _get_all_descendants(self, category_id: int) -> Set[int]:
        """
        Рекурсивно получает всех потомков категории
        """
        descendants = set()
        children = self._repo.get_children(CategoryId(category_id))
        
        for child in children:
            descendants.add(child.id.value)
            # Рекурсивно добавляем потомков каждого ребенка
            descendants.update(self._get_all_descendants(child.id.value))
        
        return descendants

    def _get_next_position(self, parent_id: Optional[int]) -> int:
        """
        Получает следующую доступную позицию для указанного родителя
        """
        if parent_id:
            siblings = self._repo.get_children(CategoryId(parent_id))
        else:
            siblings = self._get_root_categories()
        
        if not siblings:
            return 0
        
        max_position = max(cat.position for cat in siblings)
        return max_position + 1

    def _get_root_categories(self) -> list[Category]:
        """
        Получает корневые категории (без родителя)
        """
        all_categories = self._repo.list_all()
        return [cat for cat in all_categories if cat.parent_id is None] 