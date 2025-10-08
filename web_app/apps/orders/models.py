from django.db import models
from django.conf import settings
from apps.catalog.models import Product

__all__ = ["Order", "OrderItem", "OrderStatus"]


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PAID = 'paid', 'Paid'
        SHIPPED = 'shipped', 'Shipped'
        DELIVERED = 'delivered', 'Delivered'
        CANCELLED = 'cancelled', 'Cancelled'

    order_number = models.CharField(max_length=26, unique=True, default='')  # ULID/UUID-short
    user_id = models.IntegerField(null=True, blank=True)
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    address = models.TextField()

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default='KZT')  # если нужно

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['user_id', '-created_at']),
            models.Index(fields=['paid_at']),
        ]
        constraints = [
            models.CheckConstraint(check=models.Q(total_amount__gte=0), name='order_total_ge_0'),
        ]

    def __str__(self):
        return f"Order #{self.order_number} - {self.status}"


# Alias for backward compatibility  
OrderStatus = Order.Status


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, related_name='order_items')

    # Снимок атрибутов товара на момент заказа
    product_name_snapshot = models.CharField(max_length=255, default='')
    sku_snapshot = models.CharField(max_length=64, blank=True, default='')

    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)  # цена за единицу

    class Meta:
        constraints = [
            models.CheckConstraint(check=models.Q(quantity__gt=0), name='orderitem_qty_gt_0'),
            models.CheckConstraint(check=models.Q(price__gte=0), name='orderitem_price_ge_0'),
        ]

    def __str__(self):
        # Падает мягко на None и не тянет .name у удалённого товара
        product_name = self.product.name if self.product_id and self.product else self.product_name_snapshot
        return f"{self.quantity} x {product_name}"
