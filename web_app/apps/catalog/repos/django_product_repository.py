from typing import List, Optional, Tuple
from decimal import Decimal
from django.db.models import Q, F, Count
from django.db import transaction
from ..models import Product as DjangoProduct, ProductImage as DjangoProductImage
from ..domain.entities import (
    Product, ProductId, CategoryId, BrandId,
    ProductImage, ProductAttribute, Money
)
from ..interfaces import IProductRepository
from ..dtos.filter_dtos import ProductFilterInDTO


class DjangoProductRepository(IProductRepository):
    """Реализация репозитория продуктов на Django ORM"""

    def _to_domain_image(self, django_image: DjangoProductImage) -> ProductImage:
        """Преобразует Django модель изображения в доменную сущность"""
        return ProductImage(
            id=django_image.id,
            url=django_image.image.url,
            alt_text=django_image.alt_text,
            position=django_image.position,
            is_primary=django_image.is_primary
        )

    def _to_domain(self, django_product: DjangoProduct) -> Product:
        """Преобразует Django модель в доменную сущность"""
        return Product(
            id=ProductId(django_product.id),
            name=django_product.name,
            slug=django_product.slug,
            sku=django_product.sku,
            barcode=django_product.barcode,
            category_id=CategoryId(django_product.category_id),
            brand_id=BrandId(django_product.brand_id) if django_product.brand_id else None,
            description=django_product.description,
            attributes=[
                ProductAttribute(name=attr.name, value=attr.value)
                for attr in django_product.attributes.all()
            ],
            price=Money(django_product.price),
            sale_price=Money(django_product.sale_price) if django_product.sale_price else None,
            cost_price=Money(django_product.cost_price) if django_product.cost_price else None,
            stock=django_product.stock,
            is_active=django_product.is_active,
            images=[
                self._to_domain_image(image)
                for image in django_product.images.all()
            ],
            created_at=django_product.created_at,
            updated_at=django_product.updated_at
        )

    def create(self, product: Product) -> Product:
        with transaction.atomic():
            django_product = DjangoProduct.objects.create(
                name=product.name,
                slug=product.slug,
                sku=product.sku,
                barcode=product.barcode,
                category_id=product.category_id.value,
                brand_id=product.brand_id.value if product.brand_id else None,
                description=product.description,
                price=product.price.amount,
                sale_price=product.sale_price.amount if product.sale_price else None,
                cost_price=product.cost_price.amount if product.cost_price else None,
                stock=product.stock,
                is_active=product.is_active,
            )
            
            # Создаем атрибуты
            for attr in product.attributes:
                django_product.attributes.create(
                    name=attr.name,
                    value=attr.value
                )
            
            return self._to_domain(django_product)

    def update(self, product: Product) -> Product:
        with transaction.atomic():
            django_product = DjangoProduct.objects.get(id=product.id.value)
            
            # Обновляем основные поля
            django_product.name = product.name
            django_product.slug = product.slug
            django_product.sku = product.sku
            django_product.barcode = product.barcode
            django_product.description = product.description
            django_product.price = product.price.amount
            django_product.sale_price = product.sale_price.amount if product.sale_price else None
            django_product.cost_price = product.cost_price.amount if product.cost_price else None
            django_product.stock = product.stock
            django_product.is_active = product.is_active
            django_product.category_id = product.category_id.value
            django_product.brand_id = product.brand_id.value if product.brand_id else None
            
            django_product.save()
            
            # Обновляем атрибуты
            django_product.attributes.all().delete()
            for attr in product.attributes:
                django_product.attributes.create(
                    name=attr.name,
                    value=attr.value
                )
            
            return self._to_domain(django_product)

    def delete(self, product_id: ProductId) -> None:
        DjangoProduct.objects.filter(id=product_id.value).delete()

    def get_by_id(self, product_id: ProductId) -> Optional[Product]:
        """Получает продукт по ID с предзагрузкой связей"""
        try:
            django_product = (DjangoProduct.objects
                             .select_related('category', 'brand')
                             .prefetch_related('images', 'attributes')
                             .get(id=product_id.value))
            return self._to_domain(django_product)
        except DjangoProduct.DoesNotExist:
            return None

    def get_by_slug(self, slug: str) -> Optional[Product]:
        try:
            django_product = (DjangoProduct.objects
                            .select_related('category', 'brand')
                            .prefetch_related('attributes', 'images')
                            .get(slug=slug))
            return self._to_domain(django_product)
        except DjangoProduct.DoesNotExist:
            return None

    def get_by_sku(self, sku: str) -> Optional[Product]:
        try:
            django_product = (DjangoProduct.objects
                            .select_related('category', 'brand')
                            .prefetch_related('attributes', 'images')
                            .get(sku=sku))
            return self._to_domain(django_product)
        except DjangoProduct.DoesNotExist:
            return None

    def list_by_category(self, category_id: CategoryId) -> List[Product]:
        """Получает продукты по категории с оптимизацией"""
        products = (DjangoProduct.objects
                   .filter(category_id=category_id.value)
                   .select_related('category', 'brand')
                   .prefetch_related('images', 'attributes')
                   .order_by('name'))
        return [self._to_domain(product) for product in products]

    def list_by_brand(self, brand_id: BrandId) -> List[Product]:
        products = (DjangoProduct.objects
                   .filter(brand_id=brand_id.value)
                   .select_related('category', 'brand')
                   .prefetch_related('attributes', 'images')
                   .order_by('name'))
        return [self._to_domain(p) for p in products]

    def list_active(self) -> List[Product]:
        """Получает список активных продуктов с оптимизацией"""
        products = (DjangoProduct.objects
                   .filter(is_active=True)
                   .select_related('category', 'brand')
                   .prefetch_related('images', 'attributes')
                   .order_by('name'))
        return [self._to_domain(product) for product in products]

    def list_all(self) -> List[Product]:
        """Получает все продукты с оптимизацией"""
        products = (DjangoProduct.objects
                   .select_related('category', 'brand')
                   .prefetch_related('images', 'attributes')
                   .order_by('name'))
        return [self._to_domain(product) for product in products]

    def filter(
        self,
        filter_dto: ProductFilterInDTO
    ) -> Tuple[List[Product], int]:
        """Фильтрация продуктов с оптимизированными запросами"""
        from django.db.models import Prefetch
        
        queryset = (DjangoProduct.objects
                   .select_related('category', 'brand')
                   .prefetch_related(
                       'attributes',
                       Prefetch('images', 
                               queryset=DjangoProductImage.objects.order_by('position'))
                   ))

        # Apply filters (existing code remains same)
        if filter_dto.name:
            queryset = queryset.filter(name__icontains=filter_dto.name)
            
        if filter_dto.category_id:
            queryset = queryset.filter(category_id=filter_dto.category_id)
            
        if filter_dto.brand_id:
            queryset = queryset.filter(brand_id=filter_dto.brand_id)
            
        if filter_dto.min_price is not None:
            queryset = queryset.filter(price__gte=filter_dto.min_price)
            
        if filter_dto.max_price is not None:
            queryset = queryset.filter(price__lte=filter_dto.max_price)
            
        if filter_dto.in_stock is not None:
            queryset = queryset.filter(stock__gt=0) if filter_dto.in_stock else queryset.filter(stock=0)
            
        if filter_dto.is_active is not None:
            queryset = queryset.filter(is_active=filter_dto.is_active)

        # Count total items before pagination
        total_items = queryset.count()

        # Apply ordering
        if filter_dto.ordering:
            queryset = queryset.order_by(filter_dto.ordering)
        else:
            queryset = queryset.order_by('name')

        # Apply pagination
        if filter_dto.page and filter_dto.per_page:
            offset = (filter_dto.page - 1) * filter_dto.per_page
            queryset = queryset[offset:offset + filter_dto.per_page]

        products = [self._to_domain(product) for product in queryset]
        return products, total_items

    @transaction.atomic
    def update_stock(
        self, 
        product_id: ProductId, 
        quantity_delta: int
    ) -> Product:
        django_product = (DjangoProduct.objects
                        .select_for_update()
                        .get(id=product_id.value))
        
        django_product.stock = F('stock') + quantity_delta
        django_product.save()
        
        # Перечитываем для получения актуального значения
        django_product.refresh_from_db()
        return self._to_domain(django_product)

    @transaction.atomic
    def update_price(
        self, 
        product_id: ProductId,
        price: Decimal,
        sale_price: Optional[Decimal] = None
    ) -> Product:
        django_product = DjangoProduct.objects.get(id=product_id.value)
        django_product.price = price
        django_product.sale_price = sale_price
        django_product.save()
        return self._to_domain(django_product)

    def exists(self, product_id: ProductId) -> bool:
        return DjangoProduct.objects.filter(id=product_id.value).exists()

    def is_sku_unique(self, sku: str, exclude_id: Optional[int] = None) -> bool:
        queryset = DjangoProduct.objects.filter(sku=sku)
        if exclude_id:
            queryset = queryset.exclude(id=exclude_id)
        return not queryset.exists()

    def count_active_by_category(self, category_id: CategoryId) -> int:
        """Подсчитывает количество активных товаров в категории"""
        return DjangoProduct.objects.filter(
            category_id=category_id.value,
            is_active=True
        ).count() 