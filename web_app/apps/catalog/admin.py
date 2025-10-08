from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import Product, Category, Brand, ProductImage


class ProductImageInline(admin.TabularInline):
    """Инлайн для управления изображениями товаров."""
    model = ProductImage
    extra = 1
    readonly_fields = ('get_image_preview',)
    fields = ('image', 'get_image_preview', 'alt_text', 'is_primary')
    
    def get_image_preview(self, obj):
        """Превью изображения."""
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 50px; max-width: 100px;" />',
                obj.image.url
            )
        return "Нет изображения"
    get_image_preview.short_description = "Превью"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """Админка для управления товарами."""
    
    list_display = (
        'name', 
        'get_category_breadcrumb',
        'brand', 
        'get_price_formatted', 
        'stock', 
        'is_active',
        'get_image_count',
        'created_at'
    )
    
    list_filter = (
        'category', 
        'brand', 
        'is_active', 
        'created_at'
    )
    
    search_fields = (
        'name', 
        'description', 
        'sku'
    )
    
    readonly_fields = (
        'created_at', 
        'updated_at', 
        'get_image_count',
        'get_category_breadcrumb'
    )
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'slug', 'sku', 'description')
        }),
        ('Категоризация', {
            'fields': ('get_category_breadcrumb', 'category', 'brand')
        }),
        ('Цена и остатки', {
            'fields': ('price', 'stock', 'is_active')
        }),
        ('Технические данные', {
            'fields': ('created_at', 'updated_at', 'get_image_count'),
            'classes': ('collapse',)
        })
    )
    
    inlines = [ProductImageInline]
    prepopulated_fields = {'slug': ('name',)}
    
    actions = ['mark_as_active', 'mark_as_inactive', 'duplicate_product']
    
    def get_category_breadcrumb(self, obj):
        """Хлебные крошки категории."""
        if obj.category:
            breadcrumb = []
            category = obj.category
            while category:
                breadcrumb.insert(0, category.name)
                category = category.parent
            return " > ".join(breadcrumb)
        return "Без категории"
    get_category_breadcrumb.short_description = "Путь категории"
    
    def get_price_formatted(self, obj):
        """Форматированная цена."""
        return f"{obj.price:.2f} ₽"
    get_price_formatted.short_description = "Цена"
    get_price_formatted.admin_order_field = 'price'
    
    def get_image_count(self, obj):
        """Количество изображений."""
        count = obj.images.count()
        if count > 0:
            return format_html('<span style="color: green;">{} фото</span>', count)
        return format_html('<span style="color: red;">Нет фото</span>')
    get_image_count.short_description = "Изображения"
    
    def mark_as_active(self, request, queryset):
        """Массовое действие: активировать товары."""
        updated = queryset.update(is_active=True)
        self.message_user(request, f"Активировано {updated} товар(ов)")
    mark_as_active.short_description = "Активировать выбранные товары"
    
    def mark_as_inactive(self, request, queryset):
        """Массовое действие: деактивировать товары."""
        updated = queryset.update(is_active=False)
        self.message_user(request, f"Деактивировано {updated} товар(ов)")
    mark_as_inactive.short_description = "Деактивировать выбранные товары"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Админка для управления категориями."""
    
    list_display = (
        'name', 
        'get_parent_breadcrumb', 
        'get_children_count',
        'get_products_count'
    )
    
    search_fields = ('name', 'description')
    
    prepopulated_fields = {'slug': ('name',)}
    
    readonly_fields = (
        'get_children_count', 
        'get_products_count',
        'get_parent_breadcrumb'
    )
    
    def get_parent_breadcrumb(self, obj):
        """Родительская цепочка категорий."""
        if obj.parent:
            breadcrumb = []
            parent = obj.parent
            while parent:
                breadcrumb.insert(0, parent.name)
                parent = parent.parent
            return " > ".join(breadcrumb)
        return "Корневая категория"
    get_parent_breadcrumb.short_description = "Родительские категории"
    
    def get_children_count(self, obj):
        """Количество дочерних категорий."""
        count = obj.children.count()
        return f"{count} подкатегорий" if count > 0 else "Нет подкатегорий"
    get_children_count.short_description = "Подкатегории"
    
    def get_products_count(self, obj):
        """Количество товаров в категории."""
        count = obj.products.count()
        if count > 0:
            return format_html('<span style="color: green;">{} товар(ов)</span>', count)
        return format_html('<span style="color: gray;">Пустая</span>')
    get_products_count.short_description = "Товаров"


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    """Админка для управления брендами."""
    
    list_display = (
        'name', 
        'get_products_count',
        'get_logo_preview'
    )
    
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('get_products_count', 'get_logo_preview')
    
    def get_products_count(self, obj):
        """Количество товаров бренда."""
        count = obj.products.count()
        if count > 0:
            return format_html('<span style="color: green;">{} товар(ов)</span>', count)
        return format_html('<span style="color: gray;">Нет товаров</span>')
    get_products_count.short_description = "Товаров"
    
    def get_logo_preview(self, obj):
        """Превью логотипа бренда."""
        if hasattr(obj, 'logo') and obj.logo:
            return format_html(
                '<img src="{}" style="max-height: 50px; max-width: 100px;" />',
                obj.logo.url
            )
        return "Нет логотипа"
    get_logo_preview.short_description = "Логотип"


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    """Админка для управления изображениями товаров."""
    
    list_display = (
        'get_product_link',
        'get_image_preview', 
        'alt_text', 
        'is_primary'
    )
    
    list_filter = ('is_primary',)
    search_fields = ('product__name', 'alt_text')
    
    readonly_fields = ('get_image_preview', 'get_product_link')
    
    def get_product_link(self, obj):
        """Ссылка на товар."""
        url = reverse('admin:catalog_product_change', args=[obj.product.pk])
        return format_html('<a href="{}" target="_blank">{}</a>', url, obj.product.name)
    get_product_link.short_description = "Товар"
    
    def get_image_preview(self, obj):
        """Превью изображения."""
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 100px; max-width: 150px;" />',
                obj.image.url
            )
        return "Нет изображения"
    get_image_preview.short_description = "Превью"
