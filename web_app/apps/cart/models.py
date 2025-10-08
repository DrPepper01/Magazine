from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from apps.catalog.models import Product
from django.core.exceptions import ValidationError

class CartStatus(models.TextChoices):
    ACTIVE = 'active', 'Active'
    ABANDONED = 'abandoned', 'Abandoned'
    CONVERTED = 'converted', 'Converted to Order'

class Cart(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='carts', db_index=True)
    session_key = models.CharField(max_length=40, blank=True, null=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=CartStatus.choices,
        default=CartStatus.ACTIVE,
        db_index=True
    )

    class Meta:
        unique_together = ('user', 'session_key')
        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(session_key__isnull=True),
                name='unique_user_cart'
            )
        ]

    def __str__(self):
        return f"Cart ({self.user or self.session_key})"

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, related_name='cart_items')
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1, message="Quantity must be greater than 0")]
    )
    # Цена на момент добавления
    price_at_time = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Product price when added to cart",
        default=0
    )
    # Скидка на товар
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Discount amount for this item"
    )
    # Комментарии/пожелания к товару
    notes = models.TextField(
        blank=True,
        help_text="Customer notes for this item"
    )

    class Meta:
        unique_together = ('cart', 'product')

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    def clean(self):
        if self.quantity < 1:
            raise ValidationError("Quantity must be greater than 0")
