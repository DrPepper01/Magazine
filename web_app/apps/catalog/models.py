from django.db import models
from django.utils.text import slugify
from .managers import CategoryManager, BrandManager, ProductManager


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.TextField(blank=True)  # Добавлено
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='children')
    is_active = models.BooleanField(default=True)  # Добавлено
    position = models.PositiveIntegerField(default=0)  # Добавлено
    icon = models.ImageField(upload_to='categories/', blank=True)  # Добавлено

    objects = CategoryManager()

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['position', 'name']  # Обновлено
        indexes = [
            models.Index(fields=['parent', 'slug']),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Brand(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.TextField(null=True, blank=True)  # Добавлено
    logo = models.ImageField(upload_to='brands/', null=True, blank=True)  # Добавлено

    objects = BrandManager()

    class Meta:
        indexes = [models.Index(fields=['name'])]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ProductAttribute(models.Model):  # Новая модель
    name = models.CharField(max_length=100)
    value = models.CharField(max_length=100)

    class Meta:
        unique_together = ['name', 'value']

    def __str__(self):
        return f"{self.name}: {self.value}"


class Product(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    sku = models.CharField(max_length=50, unique=True, default='')  # Добавлено
    barcode = models.CharField(max_length=100, null=True, blank=True)  # Добавлено
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    brand = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    description = models.TextField(blank=True)
    attributes = models.ManyToManyField(ProductAttribute, blank=True)  # Добавлено
    price = models.DecimalField(max_digits=10, decimal_places=2)
    sale_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # Добавлено
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # Добавлено
    stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProductManager()

    class Meta:
        indexes = [
            models.Index(fields=['is_active']),
            models.Index(fields=['price']),
            models.Index(fields=['category', 'is_active']),
            models.Index(fields=['sku']),  # Добавлено
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/')
    alt_text = models.CharField(max_length=255, blank=True)
    position = models.PositiveIntegerField(default=0)  # Добавлено
    is_primary = models.BooleanField(default=False)  # Добавлено

    class Meta:
        ordering = ['position']  # Добавлено
        constraints = [  # Добавлено
            models.UniqueConstraint(
                fields=['product'],
                condition=models.Q(is_primary=True),
                name='unique_primary_image'
            )
        ]

    def clean(self):
        """Валидация модели"""
        from .validators import validate_max_images_per_product, validate_only_one_primary_image
        
        # Проверяем количество изображений (только для новых записей)
        if not self.pk:
            validate_max_images_per_product(self.product_id)
        
        # Проверяем что только одно изображение может быть главным
        if self.is_primary:
            validate_only_one_primary_image(self.product_id, exclude_image_id=self.pk)

    def __str__(self):
        return f"Image for {self.product.name}"
