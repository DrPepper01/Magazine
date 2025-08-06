from typing import Optional
from django.utils.text import slugify
from ...domain.entities import Category, CategoryId
from ...interfaces import ICategoryRepository
from ...dtos.category_dtos import CategoryCreateInDTO, CategoryDetailOutDTO
from datetime import datetime


class CategoryAlreadyExistsError(Exception):
    """Категория с таким именем или slug уже существует"""
    pass


class ParentCategoryNotFoundError(Exception):
    """Родительская категория не найдена"""
    pass


class CreateCategoryService:
    """Use-case: Создание новой категории"""

    def __init__(self, category_repo: ICategoryRepository):
        self._repo = category_repo

    def execute(self, dto: CategoryCreateInDTO) -> CategoryDetailOutDTO:
        """
        Создает новую категорию
        
        Raises:
            CategoryAlreadyExistsError: Если категория с таким именем/slug уже существует
            ParentCategoryNotFoundError: Если родительская категория не найдена
        """
        # Проверяем уникальность имени
        if not self._repo.is_name_unique(dto.name):
            raise CategoryAlreadyExistsError(f"Категория с именем '{dto.name}' уже существует")

        # Генерируем slug если не указан
        slug = dto.slug or slugify(dto.name)
        
        # Проверяем уникальность slug
        if not self._repo.is_slug_unique(slug):
            raise CategoryAlreadyExistsError(f"Категория с slug '{slug}' уже существует")

        # Проверяем существование родительской категории
        parent_id = None
        parent_category = None
        if dto.parent_id:
            parent_category = self._repo.get_by_id(CategoryId(dto.parent_id))
            if not parent_category:
                raise ParentCategoryNotFoundError(f"Родительская категория с ID {dto.parent_id} не найдена")
            
            # Проверяем что родительская категория активна
            if not parent_category.is_active:
                raise ParentCategoryNotFoundError("Нельзя создать подкатегорию для неактивной категории")
            
            parent_id = CategoryId(dto.parent_id)

        # Создаем доменную сущность
        category = Category(
            name=dto.name,
            slug=slug,
            description=dto.description,
            parent_id=parent_id,
            is_active=dto.is_active,
            position=dto.position,
            icon_url=dto.icon_url
        )

        # Сохраняем через репозиторий
        created_category = self._repo.create(category)

        # Преобразуем в DTO для ответа
        return CategoryDetailOutDTO(
            id=created_category.id.value,
            name=created_category.name,
            slug=created_category.slug,
            description=created_category.description,
            parent_id=created_category.parent_id.value if created_category.parent_id else None,
            parent_name=parent_category.name if parent_category else None,
            is_active=created_category.is_active,
            position=created_category.position,
            icon_url=created_category.icon_url,
            children_count=0,  # Новая категория не имеет дочерних
            products_count=0,  # Новая категория не имеет товаров  
            created_at=datetime.now(),  # TODO: получить реальную дату
            updated_at=datetime.now()   # TODO: получить реальную дату
        ) 