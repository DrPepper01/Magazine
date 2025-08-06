from typing import List, Optional
from django.db.models import Count
from ..models import Brand as DjangoBrand
from ..domain.entities import Brand, BrandId
from ..interfaces import IBrandRepository


class DjangoBrandRepository(IBrandRepository):
    """Реализация репозитория брендов на Django ORM"""

    def _to_domain(self, django_brand: DjangoBrand) -> Brand:
        """Преобразует Django модель в доменную сущность"""
        return Brand(
            id=BrandId(django_brand.id),
            name=django_brand.name,
            slug=django_brand.slug,
            description=django_brand.description,
            logo_url=django_brand.logo.url if django_brand.logo else None,
        )

    def create(self, brand: Brand) -> Brand:
        django_brand = DjangoBrand.objects.create(
            name=brand.name,
            slug=brand.slug,
            description=brand.description,
        )
        return self._to_domain(django_brand)

    def update(self, brand: Brand) -> Brand:
        django_brand = DjangoBrand.objects.get(id=brand.id.value)
        django_brand.name = brand.name
        django_brand.slug = brand.slug
        django_brand.description = brand.description
        django_brand.save()
        return self._to_domain(django_brand)

    def delete(self, brand_id: BrandId) -> None:
        DjangoBrand.objects.filter(id=brand_id.value).delete()

    def get_by_id(self, brand_id: BrandId) -> Optional[Brand]:
        try:
            django_brand = DjangoBrand.objects.get(id=brand_id.value)
            return self._to_domain(django_brand)
        except DjangoBrand.DoesNotExist:
            return None

    def get_by_slug(self, slug: str) -> Optional[Brand]:
        try:
            django_brand = DjangoBrand.objects.get(slug=slug)
            return self._to_domain(django_brand)
        except DjangoBrand.DoesNotExist:
            return None

    def list_all(self) -> List[Brand]:
        # Получаем все бренды с подсчетом продуктов
        brands = (DjangoBrand.objects
                 .annotate(products_count=Count('products'))
                 .order_by('name'))
        return [self._to_domain(brand) for brand in brands]

    def list_by_category(self, category_id: int) -> List[Brand]:
        # Получаем бренды, у которых есть продукты в данной категории
        brands = (DjangoBrand.objects
                 .filter(products__category_id=category_id)
                 .annotate(products_count=Count('products'))
                 .distinct()
                 .order_by('name'))
        return [self._to_domain(brand) for brand in brands]

    def exists(self, brand_id: BrandId) -> bool:
        return DjangoBrand.objects.filter(id=brand_id.value).exists() 