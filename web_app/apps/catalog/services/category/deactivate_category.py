from typing import List
from ...domain.entities import Category, CategoryId
from ...interfaces import ICategoryRepository, IProductRepository
from ...dtos.category_dtos import CategoryDetailOutDTO


class CategoryNotFoundError(Exception):
    """Категория не найдена"""
    pass


class CategoryHasActiveProductsError(Exception):
    """В категории есть активные товары"""
    pass


class DeactivateCategoryService:
    """Use-case: Деактивация категории"""

    def __init__(self, category_repo: ICategoryRepository, product_repo: IProductRepository):
        self._category_repo = category_repo
        self._product_repo = product_repo

    def execute(
        self, 
        category_id: int, 
        cascade: bool = True,
        force: bool = False
    ) -> CategoryDetailOutDTO:
        """
        Деактивирует категорию
        
        Args:
            category_id: ID категории для деактивации
            cascade: Деактивировать ли дочерние категории каскадно
            force: Принудительно деактивировать даже если есть активные товары
            
        Raises:
            CategoryNotFoundError: Если категория не найдена
            CategoryHasActiveProductsError: Если в категории есть активные товары (при force=False)
        """
        # Получаем категорию
        category = self._category_repo.get_by_id(CategoryId(category_id))
        if not category:
            raise CategoryNotFoundError(f"Категория с ID {category_id} не найдена")

        # Если категория уже неактивна, просто возвращаем её
        if not category.is_active:
            return self._category_to_dto(category)

        # Проверяем наличие активных товаров
        if not force:
            active_products_count = self._product_repo.count_active_by_category(CategoryId(category_id))
            if active_products_count > 0:
                raise CategoryHasActiveProductsError(
                    f"В категории '{category.name}' есть {active_products_count} активных товаров. "
                    f"Используйте force=True для принудительной деактивации"
                )

        # Список категорий для деактивации
        categories_to_deactivate = [category_id]
        
        # Если каскадная деактивация, добавляем всех потомков
        if cascade:
            descendants = self._get_all_descendants(category_id)
            categories_to_deactivate.extend(descendants)

        # Деактивируем категории
        deactivated_categories = []
        for cat_id in categories_to_deactivate:
            cat = self._category_repo.get_by_id(CategoryId(cat_id))
            if cat and cat.is_active:
                # Создаем неактивную версию категории
                deactivated_cat = Category(
                    id=cat.id,
                    name=cat.name,
                    slug=cat.slug,
                    description=cat.description,
                    parent_id=cat.parent_id,
                    is_active=False,  # Деактивируем
                    position=cat.position,
                    icon_url=cat.icon_url
                )
                
                # Сохраняем
                updated_cat = self._category_repo.update(deactivated_cat)
                deactivated_categories.append(updated_cat)

        # Возвращаем основную деактивированную категорию
        main_category = next(
            (cat for cat in deactivated_categories if cat.id.value == category_id),
            category
        )
        
        return self._category_to_dto(main_category)

    def _get_all_descendants(self, category_id: int) -> List[int]:
        """
        Рекурсивно получает всех потомков категории
        """
        descendants = []
        children = self._category_repo.get_children(CategoryId(category_id))
        
        for child in children:
            descendants.append(child.id.value)
            # Рекурсивно добавляем потомков каждого ребенка
            descendants.extend(self._get_all_descendants(child.id.value))
        
        return descendants

    def _category_to_dto(self, category: Category) -> CategoryDetailOutDTO:
        """Преобразует доменную сущность в DTO"""
        return CategoryDetailOutDTO(
            id=category.id.value,
            name=category.name,
            slug=category.slug,
            description=category.description,
            parent_id=category.parent_id.value if category.parent_id else None,
            parent_name=category.parent.name if category.parent else None,
            is_active=category.is_active,
            position=category.position,
            icon_url=category.icon_url,
            children_count=category.children_count,
            products_count=category.products_count,
            created_at=category.created_at,
            updated_at=category.updated_at
        ) 