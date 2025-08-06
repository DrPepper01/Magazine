from typing import Optional, Set
from django.utils.text import slugify
from ...domain.entities import Category, CategoryId
from ...interfaces import ICategoryRepository
from ...dtos.category_dtos import CategoryUpdateInDTO, CategoryDetailOutDTO
from datetime import datetime


class CategoryNotFoundError(Exception):
    """Категория не найдена"""
    pass


class CategoryAlreadyExistsError(Exception):
    """Категория с таким именем или slug уже существует"""
    pass


class CircularReferenceError(Exception):
    """Обнаружена циклическая ссылка в иерархии категорий"""
    pass


class UpdateCategoryService:
    """Use-case: Обновление категории"""

    def __init__(self, category_repo: ICategoryRepository):
        self._repo = category_repo

    def execute(self, category_id: int, dto: CategoryUpdateInDTO) -> CategoryDetailOutDTO:
        """
        Обновляет категорию
        
        Raises:
            CategoryNotFoundError: Если категория не найдена
            CategoryAlreadyExistsError: Если новое имя/slug уже используется
            CircularReferenceError: Если возникает циклическая ссылка
        """
        # Получаем существующую категорию
        existing_category = self._repo.get_by_id(CategoryId(category_id))
        if not existing_category:
            raise CategoryNotFoundError(f"Категория с ID {category_id} не найдена")

        # Проверяем уникальность имени (если изменилось)
        if dto.name and dto.name != existing_category.name:
            if not self._repo.is_name_unique(dto.name, exclude_id=category_id):
                raise CategoryAlreadyExistsError(f"Категория с именем '{dto.name}' уже существует")

        # Обрабатываем slug
        new_slug = existing_category.slug
        if dto.slug is not None:  # Явно передан slug (может быть пустым)
            new_slug = dto.slug or slugify(dto.name or existing_category.name)
        elif dto.name:  # Изменилось имя, но slug не передан
            new_slug = slugify(dto.name)

        # Проверяем уникальность slug (если изменился)
        if new_slug != existing_category.slug:
            if not self._repo.is_slug_unique(new_slug, exclude_id=category_id):
                raise CategoryAlreadyExistsError(f"Категория с slug '{new_slug}' уже существует")

        # Проверяем циклические ссылки при изменении родителя
        new_parent_id = None
        if dto.parent_id is not None:  # Явно передан parent_id (может быть None)
            if dto.parent_id:
                # Проверяем существование родительской категории
                parent_category = self._repo.get_by_id(CategoryId(dto.parent_id))
                if not parent_category:
                    raise CategoryNotFoundError(f"Родительская категория с ID {dto.parent_id} не найдена")
                
                # Проверяем что родительская категория активна
                if not parent_category.is_active:
                    raise CategoryNotFoundError("Нельзя назначить неактивную категорию родительской")
                
                # Проверяем циклические ссылки
                if self._would_create_cycle(category_id, dto.parent_id):
                    raise CircularReferenceError("Операция создаст циклическую ссылку в иерархии категорий")
                
                new_parent_id = CategoryId(dto.parent_id)
        else:
            # parent_id не передан, оставляем как есть
            new_parent_id = existing_category.parent_id

        # Создаем обновленную доменную сущность
        updated_category = Category(
            id=CategoryId(category_id),
            name=dto.name or existing_category.name,
            slug=new_slug,
            description=dto.description if dto.description is not None else existing_category.description,
            parent_id=new_parent_id,
            is_active=dto.is_active if dto.is_active is not None else existing_category.is_active,
            position=dto.position if dto.position is not None else existing_category.position,
            icon_url=dto.icon_url if dto.icon_url is not None else existing_category.icon_url
        )

        # Сохраняем изменения
        saved_category = self._repo.update(updated_category)

        # Получаем имя родительской категории если есть
        parent_name = None
        if saved_category.parent_id:
            parent_category = self._repo.get_by_id(saved_category.parent_id)
            parent_name = parent_category.name if parent_category else None

        # Преобразуем в DTO для ответа
        return CategoryDetailOutDTO(
            id=saved_category.id.value,
            name=saved_category.name,
            slug=saved_category.slug,
            description=saved_category.description,
            parent_id=saved_category.parent_id.value if saved_category.parent_id else None,
            parent_name=parent_name,
            is_active=saved_category.is_active,
            position=saved_category.position,
            icon_url=saved_category.icon_url,
            children_count=0,  # TODO: получить из репозитория
            products_count=0,  # TODO: получить из репозитория
            created_at=datetime.now(),  # TODO: получить реальную дату
            updated_at=datetime.now()   # TODO: получить реальную дату
        )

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