from django.db import models


class ProductQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def by_category(self, category_slug):
        return self.active().filter(category__slug=category_slug)

    def by_brand(self, brand_slug):
        return self.active().filter(brand__slug=brand_slug)

    def in_stock(self):
        return self.active().filter(stock__gt=0)

    def expensive(self, min_price):
        return self.active().filter(price__gte=min_price)

    def recent(self):
        return self.order_by('-created_at')
