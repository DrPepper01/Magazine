from typing import List, Optional, Dict, Any
from ...domain.entities import Category, CategoryId
from ...interfaces import ICategoryRepository
from ...dtos.category_dtos import CategoryTreeOutDTO, CategoryDetailOutDTO


class GetCategoryTreeService:
    """Use-case: Получение дерева категорий"""

    def __init__(self, category_repo: ICategoryRepository):
        self._repo = category_repo

    def execute(
        self,
        include_inactive: bool = False,
        max_depth: Optional[int] = None,
        parent_id: Optional[int] = None
    ) -> List[CategoryTreeOutDTO]:
        """
        Строит дерево категорий
        
        Args:
            include_inactive: Включать ли неактивные категории
            max_depth: Максимальная глубина (None = без ограничений)
            parent_id: ID родительской категории (None = от корня)
            
        Returns:
            Список корневых категорий с вложенными дочерними
        """
        # Получаем все категории
        if include_inactive:
            # Получаем все категории (нужно добавить метод в репозиторий)
            all_categories = self._repo.list_all()
        else:
            all_categories = self._repo.list_active()

        # Строим словарь для быстрого доступа
        categories_dict = {cat.id.value: cat for cat in all_categories}
        
        # Строим дерево
        tree = self._build_tree(
            categories_dict=categories_dict,
            parent_id=parent_id,
            max_depth=max_depth,
            current_depth=0
        )
        
        return tree

    def _build_tree(
        self,
        categories_dict: Dict[int, Category],
        parent_id: Optional[int],
        max_depth: Optional[int],
        current_depth: int
    ) -> List[CategoryTreeOutDTO]:
        """
        Рекурсивно строит дерево категорий
        """
        # Проверяем ограничение глубины
        if max_depth is not None and current_depth >= max_depth:
            return []

        # Находим дочерние категории
        children_categories = [
            cat for cat in categories_dict.values()
            if (cat.parent_id.value if cat.parent_id else None) == parent_id
        ]

        # Сортируем по позиции и имени
        children_categories.sort(key=lambda x: (x.position, x.name))

        # Строим DTO для каждой категории
        tree_nodes = []
        for category in children_categories:
            # Рекурсивно получаем детей
            children = self._build_tree(
                categories_dict=categories_dict,
                parent_id=category.id.value,
                max_depth=max_depth,
                current_depth=current_depth + 1
            )

            # Создаем DTO
            tree_node = CategoryTreeOutDTO(
                id=category.id.value,
                name=category.name,
                slug=category.slug,
                description=category.description,
                parent_id=category.parent_id.value if category.parent_id else None,
                is_active=category.is_active,
                position=category.position,
                icon_url=category.icon_url,
                children_count=len(children),
                products_count=category.products_count,
                total_products_count=self._calculate_total_products(category, categories_dict),
                depth=current_depth,
                children=children,
                created_at=category.created_at,
                updated_at=category.updated_at
            )
            
            tree_nodes.append(tree_node)

        return tree_nodes

    def _calculate_total_products(self, category: Category, categories_dict: Dict[int, Category]) -> int:
        """
        Рассчитывает общее количество товаров в категории и всех подкатегориях
        """
        total = category.products_count

        # Находим всех потомков и суммируем их товары
        for cat in categories_dict.values():
            if self._is_descendant(cat, category.id.value, categories_dict):
                total += cat.products_count

        return total

    def _is_descendant(self, category: Category, ancestor_id: int, categories_dict: Dict[int, Category]) -> bool:
        """
        Проверяет, является ли категория потомком указанной категории
        """
        current = category
        while current.parent_id:
            parent_id = current.parent_id.value
            if parent_id == ancestor_id:
                return True
            current = categories_dict.get(parent_id)
            if not current:
                break
        return False

    def get_category_path(self, category_id: int) -> List[CategoryDetailOutDTO]:
        """
        Получает путь от корня до указанной категории (хлебные крошки)
        """
        category = self._repo.get_by_id(CategoryId(category_id))
        if not category:
            return []

        path = []
        current = category
        
        # Поднимаемся по иерархии к корню
        while current:
            path_item = CategoryDetailOutDTO(
                id=current.id.value,
                name=current.name,
                slug=current.slug,
                description=current.description,
                parent_id=current.parent_id.value if current.parent_id else None,
                parent_name=current.parent.name if current.parent else None,
                is_active=current.is_active,
                position=current.position,
                icon_url=current.icon_url,
                children_count=current.children_count,
                products_count=current.products_count,
                created_at=current.created_at,
                updated_at=current.updated_at
            )
            path.append(path_item)
            
            # Переходим к родителю
            if current.parent_id:
                current = self._repo.get_by_id(current.parent_id)
            else:
                current = None

        # Возвращаем путь от корня к текущей категории
        return list(reversed(path)) 