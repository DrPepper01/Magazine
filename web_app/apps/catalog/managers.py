from django.db import models
from .querysets import ProductQuerySet


class ProductManager(models.Manager):
    def get_queryset(self):
        return ProductQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def by_category(self, category_slug):
        return self.get_queryset().by_category(category_slug)

    def by_brand(self, brand_slug):
        return self.get_queryset().by_brand(brand_slug)

    def recent(self):
        return self.get_queryset().recent()

    def expensive(self, min_price):
        return self.get_queryset().expensive(min_price)
