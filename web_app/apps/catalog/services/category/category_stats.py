from typing import List, Dict, Optional
from decimal import Decimal
from ...domain.entities import Category, CategoryId
from ...interfaces import ICategoryRepository, IProductRepository
from ...dtos.category_dtos import CategoryDetailOutDTO


class CategoryStatsOutDTO:
    """DTO для статистики категории"""
    def __init__(
        self,
        category: CategoryDetailOutDTO,
        direct_products_count: int,
        total_products_count: int,
        active_products_count: int,
        inactive_products_count: int,
        total_stock_value: Decimal,
        average_product_price: Optional[Decimal],
        subcategories_count: int,
        max_depth: int
    ):
        self.category = category
        self.direct_products_count = direct_products_count
        self.total_products_count = total_products_count
        self.active_products_count = active_products_count
        self.inactive_products_count = inactive_products_count
        self.total_stock_value = total_stock_value
        self.average_product_price = average_product_price
        self.subcategories_count = subcategories_count
        self.max_depth = max_depth


class CategoryOverviewStatsOutDTO:
    """DTO для общей статистики каталога"""
    def __init__(
        self,
        total_categories: int,
        active_categories: int,
        inactive_categories: int,
        root_categories: int,
        max_hierarchy_depth: int,
        categories_with_products: int,
        empty_categories: int,
        most_popular_categories: List[CategoryDetailOutDTO],
        largest_categories: List[CategoryDetailOutDTO]
    ):
        self.total_categories = total_categories
        self.active_categories = active_categories
        self.inactive_categories = inactive_categories
        self.root_categories = root_categories
        self.max_hierarchy_depth = max_hierarchy_depth
        self.categories_with_products = categories_with_products
        self.empty_categories = empty_categories
        self.most_popular_categories = most_popular_categories
        self.largest_categories = largest_categories


class CategoryStatsService:
    """Use-case: Статистика по категориям"""

    def __init__(self, category_repo: ICategoryRepository, product_repo: IProductRepository):
        self._category_repo = category_repo
        self._product_repo = product_repo

    def get_category_stats(self, category_id: int) -> CategoryStatsOutDTO:
        """
        Получает детальную статистику по конкретной категории
        """
        category = self._category_repo.get_by_id(CategoryId(category_id))
        if not category:
            raise ValueError(f"Категория с ID {category_id} не найдена")

        # Основная информация о категории
        category_dto = CategoryDetailOutDTO(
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

        # Статистика товаров в категории
        direct_products_count = self._product_repo.count_active_by_category(CategoryId(category_id))
        
        # Получаем все подкатегории
        all_subcategories = self._get_all_subcategories(category_id)
        subcategories_count = len(all_subcategories)
        
        # Считаем общее количество товаров включая подкатегории
        total_products_count = direct_products_count
        for subcat_id in all_subcategories:
            total_products_count += self._product_repo.count_active_by_category(CategoryId(subcat_id))

        # Статистика по активности товаров
        products_in_category = self._product_repo.list_by_category(CategoryId(category_id))
        active_products_count = sum(1 for p in products_in_category if p.is_available())
        inactive_products_count = len(products_in_category) - active_products_count

        # Финансовая статистика
        total_stock_value = Decimal('0')
        price_sum = Decimal('0')
        price_count = 0
        
        for product in products_in_category:
            if product.stock > 0:
                product_price = product.get_current_price()
                total_stock_value += product_price.amount * product.stock
                price_sum += product_price.amount
                price_count += 1

        average_product_price = price_sum / price_count if price_count > 0 else None

        # Глубина иерархии
        max_depth = self._calculate_max_depth(category_id)

        return CategoryStatsOutDTO(
            category=category_dto,
            direct_products_count=direct_products_count,
            total_products_count=total_products_count,
            active_products_count=active_products_count,
            inactive_products_count=inactive_products_count,
            total_stock_value=total_stock_value,
            average_product_price=average_product_price,
            subcategories_count=subcategories_count,
            max_depth=max_depth
        )

    def get_overview_stats(self) -> CategoryOverviewStatsOutDTO:
        """
        Получает общую статистику по всем категориям
        """
        all_categories = self._category_repo.list_all()
        active_categories = [cat for cat in all_categories if cat.is_active]
        
        # Основные счетчики
        total_categories = len(all_categories)
        active_count = len(active_categories)
        inactive_count = total_categories - active_count
        
        # Корневые категории
        root_categories = [cat for cat in all_categories if cat.parent_id is None]
        root_count = len(root_categories)
        
        # Максимальная глубина иерархии
        max_depth = 0
        for root_cat in root_categories:
            depth = self._calculate_max_depth(root_cat.id.value)
            max_depth = max(max_depth, depth)
        
        # Категории с товарами и пустые
        categories_with_products = 0
        empty_categories = 0
        category_product_counts = []
        
        for category in all_categories:
            products_count = self._product_repo.count_active_by_category(category.id)
            if products_count > 0:
                categories_with_products += 1
                category_product_counts.append((category, products_count))
            else:
                empty_categories += 1
        
        # Самые популярные категории (по количеству товаров)
        category_product_counts.sort(key=lambda x: x[1], reverse=True)
        top_categories = category_product_counts[:5]
        
        most_popular_categories = [
            CategoryDetailOutDTO(
                id=cat.id.value,
                name=cat.name,
                slug=cat.slug,
                description=cat.description,
                parent_id=cat.parent_id.value if cat.parent_id else None,
                parent_name=cat.parent.name if cat.parent else None,
                is_active=cat.is_active,
                position=cat.position,
                icon_url=cat.icon_url,
                children_count=cat.children_count,
                products_count=count,
                created_at=cat.created_at,
                updated_at=cat.updated_at
            )
            for cat, count in top_categories
        ]
        
        # Самые большие категории (по количеству подкатегорий)
        category_children_counts = []
        for category in all_categories:
            children_count = len(self._get_all_subcategories(category.id.value))
            if children_count > 0:
                category_children_counts.append((category, children_count))
        
        category_children_counts.sort(key=lambda x: x[1], reverse=True)
        top_by_children = category_children_counts[:5]
        
        largest_categories = [
            CategoryDetailOutDTO(
                id=cat.id.value,
                name=cat.name,
                slug=cat.slug,
                description=cat.description,
                parent_id=cat.parent_id.value if cat.parent_id else None,
                parent_name=cat.parent.name if cat.parent else None,
                is_active=cat.is_active,
                position=cat.position,
                icon_url=cat.icon_url,
                children_count=count,
                products_count=cat.products_count,
                created_at=cat.created_at,
                updated_at=cat.updated_at
            )
            for cat, count in top_by_children
        ]

        return CategoryOverviewStatsOutDTO(
            total_categories=total_categories,
            active_categories=active_count,
            inactive_categories=inactive_count,
            root_categories=root_count,
            max_hierarchy_depth=max_depth,
            categories_with_products=categories_with_products,
            empty_categories=empty_categories,
            most_popular_categories=most_popular_categories,
            largest_categories=largest_categories
        )

    def _get_all_subcategories(self, category_id: int) -> List[int]:
        """
        Рекурсивно получает все подкатегории
        """
        subcategories = []
        children = self._category_repo.get_children(CategoryId(category_id))
        
        for child in children:
            subcategories.append(child.id.value)
            # Рекурсивно добавляем подкатегории детей
            subcategories.extend(self._get_all_subcategories(child.id.value))
        
        return subcategories

    def _calculate_max_depth(self, category_id: int) -> int:
        """
        Рассчитывает максимальную глубину от данной категории
        """
        children = self._category_repo.get_children(CategoryId(category_id))
        if not children:
            return 0
        
        max_child_depth = 0
        for child in children:
            child_depth = self._calculate_max_depth(child.id.value)
            max_child_depth = max(max_child_depth, child_depth)
        
        return max_child_depth + 1 