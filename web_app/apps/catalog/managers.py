from django.db import models
from django.db.models import Count
from .querysets import CategoryQuerySet, BrandQuerySet, ProductQuerySet


class CategoryManager(models.Manager):
    """Manager для Category с дополнительными методами."""
    
    def get_queryset(self):
        return CategoryQuerySet(self.model, using=self._db)
    
    def active(self):
        return self.get_queryset().active()
    
    def root(self):
        return self.get_queryset().root()
    
    def with_children_count(self):
        return self.get_queryset().with_children_count()
    
    def by_slug(self, slug):
        return self.get_queryset().by_slug(slug)
    
    def with_products_count(self):
        return self.get_queryset().with_products_count()
    
    def ordered(self):
        return self.get_queryset().ordered()


class BrandManager(models.Manager):
    """Manager для Brand с дополнительными методами."""
    
    def get_queryset(self):
        return BrandQuerySet(self.model, using=self._db)
    
    def active(self):
        return self.get_queryset().active()
    
    def by_slug(self, slug):
        return self.get_queryset().by_slug(slug)


class ProductManager(models.Manager):
    """Manager для Product с дополнительными методами."""
    
    def get_queryset(self):
        return ProductQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()
    
    def in_stock(self):
        return self.get_queryset().in_stock()
    
    def available(self):
        return self.get_queryset().available()

    def by_category(self, category):
        return self.get_queryset().by_category(category)

    def by_brand(self, brand):
        return self.get_queryset().by_brand(brand)
    
    def by_price_range(self, min_price=None, max_price=None):
        return self.get_queryset().by_price_range(min_price, max_price)
    
    def search(self, query):
        return self.get_queryset().search(query)
    
    def with_images_count(self):
        return self.get_queryset().with_images_count()
    
    def ordered_by_name(self):
        return self.get_queryset().ordered_by_name()
    
    def ordered_by_price(self):
        return self.get_queryset().ordered_by_price()
    
    def by_sku(self, sku):
        return self.get_queryset().by_sku(sku)

    def recent(self):
        return self.get_queryset().recent()

    def expensive(self, min_price):
        return self.get_queryset().expensive(min_price)
