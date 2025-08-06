from typing import List, Optional
from django.db.models import Count, Q
from ..models import Category as DjangoCategory
from ..domain.entities import Category, CategoryId
from ..interfaces import ICategoryRepository


class DjangoCategoryRepository(ICategoryRepository):
    """Реализация репозитория категорий на Django ORM"""

    def _to_domain(self, django_category: DjangoCategory) -> Category:
        """Преобразует Django модель в доменную сущность"""
        return Category(
            id=CategoryId(django_category.id),
            name=django_category.name,
            slug=django_category.slug,
            description=django_category.description,
            parent_id=CategoryId(django_category.parent.id) if django_category.parent else None,
            is_active=django_category.is_active,
            position=django_category.position,
            icon_url=django_category.icon.url if django_category.icon else None
        )

    def create(self, category: Category) -> Category:
        django_category = DjangoCategory.objects.create(
            name=category.name,
            slug=category.slug,
            description=category.description,
            parent_id=category.parent_id.value if category.parent_id else None,
            is_active=category.is_active,
            position=category.position,
        )
        return self._to_domain(django_category)

    def update(self, category: Category) -> Category:
        django_category = DjangoCategory.objects.get(id=category.id.value)
        django_category.name = category.name
        django_category.slug = category.slug
        django_category.description = category.description
        django_category.parent_id = category.parent_id.value if category.parent_id else None
        django_category.is_active = category.is_active
        django_category.position = category.position
        django_category.save()
        return self._to_domain(django_category)

    def delete(self, category_id: CategoryId) -> None:
        DjangoCategory.objects.filter(id=category_id.value).delete()

    def get_by_id(self, category_id: CategoryId) -> Optional[Category]:
        """Получает категорию по ID с предзагрузкой связей"""
        try:
            category = (DjangoCategory.objects
                       .select_related('parent')
                       .prefetch_related('children')
                       .get(id=category_id.value))
            return self._to_domain(category)
        except DjangoCategory.DoesNotExist:
            return None

    def get_by_slug(self, slug: str) -> Optional[Category]:
        try:
            django_category = DjangoCategory.objects.get(slug=slug)
            return self._to_domain(django_category)
        except DjangoCategory.DoesNotExist:
            return None

    def get_tree(self) -> List[Category]:
        # Получаем все категории с подсчетом продуктов
        categories = (DjangoCategory.objects
                     .annotate(products_count=Count('products'))
                     .select_related('parent')
                     .order_by('position', 'name'))
        return [self._to_domain(cat) for cat in categories]

    def get_children(self, parent_id: CategoryId) -> List[Category]:
        children = (DjangoCategory.objects
                   .filter(parent_id=parent_id.value)
                   .select_related('parent')
                   .order_by('position', 'name'))
        return [self._to_domain(child) for child in children]

    def get_parent_chain(self, category_id: CategoryId) -> List[Category]:
        category = DjangoCategory.objects.get(id=category_id.value)
        chain = []
        current = category
        
        while current:
            chain.append(self._to_domain(current))
            current = current.parent
            
        return list(reversed(chain))

    def list_active(self) -> List[Category]:
        """Получает список активных категорий с оптимизацией запросов"""
        categories = (DjangoCategory.objects
                     .filter(is_active=True)
                     .select_related('parent')  # Оптимизация для родительских категорий
                     .prefetch_related('children')  # Предзагрузка дочерних категорий
                     .order_by('position', 'name'))
        return [self._to_domain(cat) for cat in categories]

    def list_by_parent(self, parent_id: Optional[CategoryId]) -> List[Category]:
        """Получает дочерние категории с оптимизацией"""
        queryset = DjangoCategory.objects.select_related('parent')
        
        if parent_id:
            queryset = queryset.filter(parent_id=parent_id.value)
        else:
            queryset = queryset.filter(parent__isnull=True)
            
        categories = queryset.order_by('position', 'name')
        return [self._to_domain(cat) for cat in categories]

    def list_all(self) -> List[Category]:
        """Получает список всех категорий с оптимизацией"""
        categories = (DjangoCategory.objects
                     .select_related('parent')
                     .prefetch_related('children')
                     .order_by('position', 'name'))
        return [self._to_domain(cat) for cat in categories]

    def exists(self, category_id: CategoryId) -> bool:
        return DjangoCategory.objects.filter(id=category_id.value).exists()

    def is_name_unique(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Проверяет уникальность имени категории"""
        queryset = DjangoCategory.objects.filter(name=name)
        if exclude_id:
            queryset = queryset.exclude(id=exclude_id)
        return not queryset.exists()

    def is_slug_unique(self, slug: str, exclude_id: Optional[int] = None) -> bool:
        """Проверяет уникальность slug категории"""
        queryset = DjangoCategory.objects.filter(slug=slug)
        if exclude_id:
            queryset = queryset.exclude(id=exclude_id)
        return not queryset.exists() 