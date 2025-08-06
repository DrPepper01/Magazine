from rest_framework import serializers


# Category Serializers
class CategoryCreateSerializer(serializers.Serializer):
    """Сериализатор для создания категории"""
    name = serializers.CharField(max_length=100)
    slug = serializers.SlugField(max_length=100, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    parent_id = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    is_active = serializers.BooleanField(default=True)
    position = serializers.IntegerField(default=0, min_value=0)
    icon_url = serializers.URLField(required=False, allow_blank=True)


class CategoryUpdateSerializer(serializers.Serializer):
    """Сериализатор для обновления категории"""
    name = serializers.CharField(max_length=100, required=False)
    slug = serializers.SlugField(max_length=100, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    parent_id = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    is_active = serializers.BooleanField(required=False)
    position = serializers.IntegerField(required=False, min_value=0)
    icon_url = serializers.URLField(required=False, allow_blank=True)


class CategoryListSerializer(serializers.Serializer):
    """Сериализатор для списка категорий"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    slug = serializers.CharField()
    description = serializers.CharField()
    parent_id = serializers.IntegerField(allow_null=True)
    parent_name = serializers.CharField(allow_null=True)
    is_active = serializers.BooleanField()
    position = serializers.IntegerField()
    icon_url = serializers.URLField(allow_null=True)
    children_count = serializers.IntegerField()
    products_count = serializers.IntegerField()


class CategoryDetailSerializer(serializers.Serializer):
    """Сериализатор для детальной информации о категории"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    slug = serializers.CharField()
    description = serializers.CharField()
    parent_id = serializers.IntegerField(allow_null=True)
    parent_name = serializers.CharField(allow_null=True)
    is_active = serializers.BooleanField()
    position = serializers.IntegerField()
    icon_url = serializers.URLField(allow_null=True)
    children_count = serializers.IntegerField()
    products_count = serializers.IntegerField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class CategoryDeactivateSerializer(serializers.Serializer):
    """Сериализатор для деактивации категории"""
    cascade = serializers.BooleanField(default=True)
    force = serializers.BooleanField(default=False)


class CategoryTreeSerializer(serializers.Serializer):
    """Сериализатор для дерева категорий"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    slug = serializers.CharField()
    description = serializers.CharField()
    parent_id = serializers.IntegerField(allow_null=True)
    is_active = serializers.BooleanField()
    position = serializers.IntegerField()
    icon_url = serializers.URLField(allow_null=True)
    children_count = serializers.IntegerField()
    products_count = serializers.IntegerField()
    total_products_count = serializers.IntegerField()
    depth = serializers.IntegerField()
    children = serializers.ListField(child=serializers.DictField(), allow_empty=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class CategoryTreeFilterSerializer(serializers.Serializer):
    """Сериализатор для фильтрации дерева категорий"""
    include_inactive = serializers.BooleanField(default=False)
    max_depth = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    parent_id = serializers.IntegerField(required=False, allow_null=True, min_value=1)


class CategoryMoveSerializer(serializers.Serializer):
    """Сериализатор для перемещения категории"""
    new_parent_id = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    new_position = serializers.IntegerField(required=False, allow_null=True, min_value=0)


class CategoryReorderSerializer(serializers.Serializer):
    """Сериализатор для переупорядочивания категорий"""
    parent_id = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    ordered_category_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        min_length=1
    )


class CategoryStatsSerializer(serializers.Serializer):
    """Сериализатор для статистики категории"""
    category = CategoryDetailSerializer()
    direct_products_count = serializers.IntegerField()
    total_products_count = serializers.IntegerField()
    active_products_count = serializers.IntegerField()
    inactive_products_count = serializers.IntegerField()
    total_stock_value = serializers.DecimalField(max_digits=15, decimal_places=2)
    average_product_price = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    subcategories_count = serializers.IntegerField()
    max_depth = serializers.IntegerField()


class CategoryOverviewStatsSerializer(serializers.Serializer):
    """Сериализатор для общей статистики каталога"""
    total_categories = serializers.IntegerField()
    active_categories = serializers.IntegerField()
    inactive_categories = serializers.IntegerField()
    root_categories = serializers.IntegerField()
    max_hierarchy_depth = serializers.IntegerField()
    categories_with_products = serializers.IntegerField()
    empty_categories = serializers.IntegerField()
    most_popular_categories = CategoryDetailSerializer(many=True)
    largest_categories = CategoryDetailSerializer(many=True)


# Product Serializers
from decimal import Decimal


class ProductAttributeSerializer(serializers.Serializer):
    """Сериализатор для атрибута продукта"""
    name = serializers.CharField(max_length=100)
    value = serializers.CharField(max_length=100)


class ProductImageCreateSerializer(serializers.Serializer):
    """Сериализатор для добавления изображения"""
    image = serializers.ImageField()
    alt_text = serializers.CharField(max_length=255, required=False, allow_blank=True)
    position = serializers.IntegerField(min_value=0, required=False)
    is_primary = serializers.BooleanField(default=False)


class ProductImageUpdateSerializer(serializers.Serializer):
    """Сериализатор для обновления изображения"""
    alt_text = serializers.CharField(max_length=255, required=False, allow_blank=True)
    position = serializers.IntegerField(min_value=0, required=False)
    is_primary = serializers.BooleanField(required=False)


class ProductImageSerializer(serializers.Serializer):
    """Сериализатор для отображения изображения"""
    id = serializers.IntegerField()
    product_id = serializers.IntegerField()
    url = serializers.URLField()
    alt_text = serializers.CharField()
    position = serializers.IntegerField()
    is_primary = serializers.BooleanField()


class ProductImageReorderSerializer(serializers.Serializer):
    """Сериализатор для переупорядочивания изображений"""
    ordered_image_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        min_length=1
    )


class ProductImageSetPrimarySerializer(serializers.Serializer):
    """Сериализатор для установки главного изображения"""
    image_id = serializers.IntegerField(min_value=1)


# Input Serializers
class ProductCreateSerializer(serializers.Serializer):
    """Сериализатор для создания продукта"""
    name = serializers.CharField(max_length=200)
    slug = serializers.SlugField(max_length=200, required=False, allow_blank=True)
    sku = serializers.CharField(max_length=50)
    barcode = serializers.CharField(max_length=100, required=False, allow_blank=True)
    category_id = serializers.IntegerField(min_value=1)
    brand_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    description = serializers.CharField(required=False, allow_blank=True)
    attributes = ProductAttributeSerializer(many=True, required=False)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))
    sale_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True, min_value=Decimal('0.01'))
    cost_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True, min_value=Decimal('0'))
    stock = serializers.IntegerField(min_value=0, default=0)
    is_active = serializers.BooleanField(default=True)

    def validate_sku(self, value):
        """Валидация формата SKU"""
        import re
        # SKU должен содержать только буквы, цифры, дефисы и подчеркивания
        if not re.match(r'^[A-Za-z0-9_-]+$', value):
            raise serializers.ValidationError(
                "SKU может содержать только буквы, цифры, дефисы и подчеркивания"
            )
        return value.upper()  # Приводим к верхнему регистру

    def validate_slug(self, value):
        """Валидация и автогенерация slug"""
        if not value:
            # Если slug не указан, генерируем из name
            # Получаем name из validated_data через self.initial_data
            name = self.initial_data.get('name')
            if name:
                from django.utils.text import slugify
                value = slugify(name)
        return value

    def validate(self, data):
        """Валидация связанных полей"""
        price = data.get('price')
        sale_price = data.get('sale_price')
        cost_price = data.get('cost_price')

        # Валидируем цены
        if sale_price is not None and sale_price >= price:
            raise serializers.ValidationError(
                "Цена со скидкой должна быть меньше обычной цены"
            )

        if cost_price is not None and cost_price >= price:
            raise serializers.ValidationError(
                "Себестоимость должна быть меньше цены продажи"
            )

        # Автогенерируем slug если не указан
        if not data.get('slug'):
            from django.utils.text import slugify
            data['slug'] = slugify(data['name'])

        return data


class ProductStockUpdateSerializer(serializers.Serializer):
    """Сериализатор для обновления остатков"""
    quantity_delta = serializers.IntegerField()
    allow_negative = serializers.BooleanField(default=False)


class ProductFilterSerializer(serializers.Serializer):
    """Сериализатор для фильтрации продуктов"""
    category_id = serializers.IntegerField(required=False)
    brand_id = serializers.IntegerField(required=False)
    price_min = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False
    )
    price_max = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False
    )
    in_stock = serializers.BooleanField(required=False)
    is_active = serializers.BooleanField(required=False)
    search_query = serializers.CharField(required=False)
    sort_by = serializers.ChoiceField(
        choices=[
            'name', '-name',
            'price', '-price',
            'created_at', '-created_at'
        ],
        default='name'
    )
    page = serializers.IntegerField(min_value=1, default=1)
    per_page = serializers.IntegerField(min_value=1, max_value=100, default=20)


# Output Serializers
class ProductListSerializer(serializers.Serializer):
    """Сериализатор для списка продуктов"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    slug = serializers.CharField()
    sku = serializers.CharField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    sale_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        allow_null=True
    )
    stock = serializers.IntegerField()
    is_active = serializers.BooleanField()
    primary_image = ProductImageSerializer(allow_null=True)
    category_name = serializers.CharField()
    brand_name = serializers.CharField(allow_null=True)


class ProductDetailSerializer(serializers.Serializer):
    """Сериализатор для детальной информации о продукте"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    slug = serializers.CharField()
    sku = serializers.CharField()
    barcode = serializers.CharField(allow_null=True)
    description = serializers.CharField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    sale_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        allow_null=True
    )
    cost_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        allow_null=True
    )
    stock = serializers.IntegerField()
    is_active = serializers.BooleanField()
    category_id = serializers.IntegerField()
    category_name = serializers.CharField()
    brand_id = serializers.IntegerField(allow_null=True)
    brand_name = serializers.CharField(allow_null=True)
    attributes = ProductAttributeSerializer(many=True)
    images = ProductImageSerializer(many=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField() 


class ProductUpdateSerializer(serializers.Serializer):
    """Сериализатор для обновления продукта"""
    name = serializers.CharField(max_length=200, required=False)
    slug = serializers.SlugField(max_length=200, required=False, allow_blank=True)
    sku = serializers.CharField(max_length=50, required=False)
    barcode = serializers.CharField(max_length=100, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    category_id = serializers.IntegerField(min_value=1, required=False)
    brand_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'), required=False)
    sale_price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'), required=False, allow_null=True)
    cost_price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0'), required=False, allow_null=True)
    stock = serializers.IntegerField(min_value=0, required=False)
    attributes = ProductAttributeSerializer(many=True, required=False)
    is_active = serializers.BooleanField(required=False)

    def validate_sku(self, value):
        """Валидация формата SKU"""
        if value is not None:
            import re
            # SKU должен содержать только буквы, цифры, дефисы и подчеркивания
            if not re.match(r'^[A-Za-z0-9_-]+$', value):
                raise serializers.ValidationError(
                    "SKU может содержать только буквы, цифры, дефисы и подчеркивания"
                )
            return value.upper()  # Приводим к верхнему регистру
        return value

    def validate(self, data):
        """Валидация связанных полей"""
        price = data.get('price')
        sale_price = data.get('sale_price')
        cost_price = data.get('cost_price')

        # Валидируем цены только если они переданы
        if price is not None and sale_price is not None:
            if sale_price >= price:
                raise serializers.ValidationError(
                    "Цена со скидкой должна быть меньше обычной цены"
                )

        if price is not None and cost_price is not None:
            if cost_price >= price:
                raise serializers.ValidationError(
                    "Себестоимость должна быть меньше цены продажи"
                )

        # Автогенерируем slug если изменилось имя, но slug не указан
        if data.get('name') and not data.get('slug'):
            from django.utils.text import slugify
            data['slug'] = slugify(data['name'])

        return data 


# Bulk Operations Serializers
class BulkUpdatePricesSerializer(serializers.Serializer):
    """Сериализатор для массового обновления цен"""
    updates = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        help_text="Список обновлений: [{'id': 1, 'price': 100, 'sale_price': 80}, ...]"
    )
    fail_fast = serializers.BooleanField(default=False, help_text="Остановиться при первой ошибке")


class BulkUpdateCategoriesSerializer(serializers.Serializer):
    """Сериализатор для массового изменения категорий"""
    updates = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        help_text="Список обновлений: [{'id': 1, 'category_id': 5}, ...]"
    )
    fail_fast = serializers.BooleanField(default=False)


class BulkUpdateStockSerializer(serializers.Serializer):
    """Сериализатор для массового обновления остатков"""
    updates = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        help_text="Список обновлений: [{'id': 1, 'stock': 100}, {'id': 2, 'stock_delta': -5}, ...]"
    )
    fail_fast = serializers.BooleanField(default=False)


class BulkDeactivateSerializer(serializers.Serializer):
    """Сериализатор для массовой деактивации"""
    product_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        min_length=1
    )
    force = serializers.BooleanField(default=False)
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


# Inventory Serializers
class InventoryReportSerializer(serializers.Serializer):
    """Сериализатор для отчета по инвентаризации"""
    category_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    include_inactive = serializers.BooleanField(default=False)
    low_stock_threshold = serializers.IntegerField(min_value=0, default=10)
    overstock_threshold = serializers.IntegerField(min_value=1, default=1000)


class InventoryItemSerializer(serializers.Serializer):
    """Сериализатор для элемента инвентаризации"""
    product_id = serializers.IntegerField()
    sku = serializers.CharField()
    name = serializers.CharField()
    category_name = serializers.CharField()
    current_stock = serializers.IntegerField()
    stock_value = serializers.DecimalField(max_digits=15, decimal_places=2)
    days_since_last_sale = serializers.IntegerField(allow_null=True)
    stock_status = serializers.CharField()
    recommended_action = serializers.CharField()


class InventorySummarySerializer(serializers.Serializer):
    """Сериализатор для сводки инвентаризации"""
    total_products = serializers.IntegerField()
    in_stock_products = serializers.IntegerField()
    low_stock_products = serializers.IntegerField()
    out_of_stock_products = serializers.IntegerField()
    overstock_products = serializers.IntegerField()
    total_stock_value = serializers.DecimalField(max_digits=15, decimal_places=2)
    categories_breakdown = serializers.DictField()


class BulkResultSerializer(serializers.Serializer):
    """Сериализатор для результата массовой операции"""
    total_processed = serializers.IntegerField()
    success_count = serializers.IntegerField()
    failure_count = serializers.IntegerField()
    successful = ProductDetailSerializer(many=True)
    failed = serializers.ListField(child=serializers.DictField()) 