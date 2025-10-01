from django.db import models
from django.db.models import Count, Q


class CategoryQuerySet(models.QuerySet):
    """QuerySet для Category с дополнительными методами."""
    
    def active(self):
        return self.filter(is_active=True)
    
    def root(self):
        return self.filter(parent__isnull=True)
    
    def with_children_count(self):
        return self.annotate(children_count=Count('children'))
    
    def by_slug(self, slug):
        return self.get(slug=slug)
    
    def with_products_count(self):
        return self.annotate(products_count=Count('products'))
    
    def ordered(self):
        return self.order_by('position', 'name')


class BrandQuerySet(models.QuerySet):
    """QuerySet для Brand с дополнительными методами."""
    
    def active(self):
        # У Brand нет поля is_active, возвращаем все
        return self.all()
    
    def by_slug(self, slug):
        return self.get(slug=slug)


class ProductQuerySet(models.QuerySet):
    """QuerySet для Product с дополнительными методами."""
    
    def active(self):
        return self.filter(is_active=True)

    def in_stock(self):
        return self.filter(stock__gt=0)
    
    def available(self):
        return self.active().in_stock()

    def by_category(self, category):
        if hasattr(category, 'id'):
            return self.filter(category=category)
        else:
            return self.filter(category__slug=category)

    def by_brand(self, brand):
        if hasattr(brand, 'id'):
            return self.filter(brand=brand)
        else:
            return self.filter(brand__slug=brand)
    
    def by_price_range(self, min_price=None, max_price=None):
        queryset = self
        if min_price is not None:
            queryset = queryset.filter(price__gte=min_price)
        if max_price is not None:
            queryset = queryset.filter(price__lte=max_price)
        return queryset
    
    def search(self, query):
        return self.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query) |
            Q(sku__icontains=query)
        )
    
    def with_images_count(self):
        # Предполагаем что есть связанная модель images
        return self.annotate(images_count=Count('images'))
    
    def ordered_by_name(self):
        return self.order_by('name')
    
    def ordered_by_price(self):
        return self.order_by('price')
    
    def by_sku(self, sku):
        return self.get(sku=sku)

    def expensive(self, min_price):
        return self.active().filter(price__gte=min_price)

    def recent(self):
        return self.order_by('-created_at')
