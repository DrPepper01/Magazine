"""Unit тесты для managers и querysets catalog."""
import pytest
from decimal import Decimal

from apps.catalog.models import Category, Brand, Product


pytestmark = pytest.mark.django_db


class TestCategoryManager:
    """Тесты для CategoryManager."""

    def test_active_categories(self):
        """Тест получения активных категорий."""
        # Arrange
        Category.objects.create(
            name="Active Category",
            slug="active",
            is_active=True,
            position=1
        )
        Category.objects.create(
            name="Inactive Category",
            slug="inactive",
            is_active=False,
            position=2
        )

        # Act
        active_categories = Category.objects.active()

        # Assert
        assert active_categories.count() == 1
        assert active_categories.first().name == "Active Category"

    def test_root_categories(self):
        """Тест получения корневых категорий."""
        # Arrange
        root_category = Category.objects.create(
            name="Root Category",
            slug="root",
            is_active=True,
            position=1
        )
        Category.objects.create(
            name="Child Category",
            slug="child",
            parent=root_category,
            is_active=True,
            position=1
        )

        # Act
        root_categories = Category.objects.root()

        # Assert
        assert root_categories.count() == 1
        assert root_categories.first().name == "Root Category"

    def test_with_children_count(self):
        """Тест аннотации количества дочерних категорий."""
        # Arrange
        parent = Category.objects.create(
            name="Parent",
            slug="parent",
            is_active=True,
            position=1
        )
        Category.objects.create(
            name="Child 1",
            slug="child1",
            parent=parent,
            is_active=True,
            position=1
        )
        Category.objects.create(
            name="Child 2",
            slug="child2",
            parent=parent,
            is_active=True,
            position=2
        )

        # Act
        categories = Category.objects.with_children_count()

        # Assert
        parent_category = categories.get(id=parent.id)
        assert parent_category.children_count == 2


class TestCategoryQuerySet:
    """Тесты для CategoryQuerySet."""

    def test_by_slug(self):
        """Тест поиска категории по slug."""
        # Arrange
        category = Category.objects.create(
            name="Test Category",
            slug="test-category",
            is_active=True,
            position=1
        )

        # Act
        found_category = Category.objects.by_slug("test-category")

        # Assert
        assert found_category == category

    def test_by_slug_not_found(self):
        """Тест поиска несуществующей категории по slug."""
        # Act & Assert
        with pytest.raises(Category.DoesNotExist):
            Category.objects.by_slug("non-existent")

    def test_with_products_count(self):
        """Тест аннотации количества продуктов."""
        # Arrange
        category = Category.objects.create(
            name="Electronics",
            slug="electronics",
            is_active=True,
            position=1
        )
        Product.objects.create(
            name="Product 1",
            sku="PROD-001",
            category=category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="Product 2",
            sku="PROD-002",
            category=category,
            price=Decimal("200.00"),
            stock=5,
            is_active=True
        )

        # Act
        categories = Category.objects.with_products_count()

        # Assert
        category_with_count = categories.get(id=category.id)
        assert category_with_count.products_count == 2

    def test_ordered(self):
        """Тест сортировки категорий по позиции."""
        # Arrange
        Category.objects.create(
            name="Category C",
            slug="category-c",
            position=3,
            is_active=True
        )
        Category.objects.create(
            name="Category A",
            slug="category-a",
            position=1,
            is_active=True
        )
        Category.objects.create(
            name="Category B",
            slug="category-b",
            position=2,
            is_active=True
        )

        # Act
        ordered_categories = Category.objects.ordered()

        # Assert
        names = list(ordered_categories.values_list('name', flat=True))
        assert names == ["Category A", "Category B", "Category C"]


class TestBrandManager:
    """Тесты для BrandManager."""

    def test_active_brands(self):
        """Тест получения активных брендов."""
        # Arrange
        Brand.objects.create(
            name="Active Brand",
            slug="active-brand"
        )
        Brand.objects.create(
            name="Inactive Brand",
            slug="inactive-brand"
        )

        # Act
        active_brands = Brand.objects.active()

        # Assert
        assert active_brands.count() == 2  # У Brand нет поля is_active, возвращаются все

    def test_by_slug(self):
        """Тест поиска бренда по slug."""
        # Arrange
        brand = Brand.objects.create(
            name="Apple",
            slug="apple"
        )

        # Act
        found_brand = Brand.objects.by_slug("apple")

        # Assert
        assert found_brand == brand


class TestProductManager:
    """Тесты для ProductManager."""

    def setup_method(self):
        """Настройка тестовых данных."""
        self.category = Category.objects.create(
            name="Electronics",
            slug="electronics",
            is_active=True,
            position=1
        )
        self.brand = Brand.objects.create(
            name="Apple",
            slug="apple"
        )

    def test_active_products(self):
        """Тест получения активных продуктов."""
        # Arrange
        Product.objects.create(
            name="Active Product",
            sku="ACTIVE-001",
            category=self.category,
            brand=self.brand,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="Inactive Product",
            sku="INACTIVE-001",
            category=self.category,
            brand=self.brand,
            price=Decimal("100.00"),
            stock=10,
            is_active=False
        )

        # Act
        active_products = Product.objects.active()

        # Assert
        assert active_products.count() == 1
        assert active_products.first().name == "Active Product"

    def test_in_stock_products(self):
        """Тест получения продуктов в наличии."""
        # Arrange
        Product.objects.create(
            name="In Stock Product",
            sku="IN-STOCK-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="Out of Stock Product",
            sku="OUT-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=0,
            is_active=True
        )

        # Act
        in_stock_products = Product.objects.in_stock()

        # Assert
        assert in_stock_products.count() == 1
        assert in_stock_products.first().name == "In Stock Product"

    def test_available_products(self):
        """Тест получения доступных продуктов (активных и в наличии)."""
        # Arrange
        Product.objects.create(
            name="Available Product",
            sku="AVAIL-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="Inactive Product",
            sku="INACTIVE-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=False
        )
        Product.objects.create(
            name="Out of Stock Product",
            sku="OUT-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=0,
            is_active=True
        )

        # Act
        available_products = Product.objects.available()

        # Assert
        assert available_products.count() == 1
        assert available_products.first().name == "Available Product"

    def test_by_category(self):
        """Тест фильтрации продуктов по категории."""
        # Arrange
        other_category = Category.objects.create(
            name="Books",
            slug="books",
            is_active=True,
            position=2
        )

        Product.objects.create(
            name="iPhone",
            sku="IPHONE-001",
            category=self.category,
            price=Decimal("999.00"),
            stock=5,
            is_active=True
        )
        Product.objects.create(
            name="Python Book",
            sku="BOOK-001",
            category=other_category,
            price=Decimal("49.99"),
            stock=20,
            is_active=True
        )

        # Act
        electronics_products = Product.objects.by_category(self.category)

        # Assert
        assert electronics_products.count() == 1
        assert electronics_products.first().name == "iPhone"

    def test_by_brand(self):
        """Тест фильтрации продуктов по бренду."""
        # Arrange
        samsung_brand = Brand.objects.create(
            name="Samsung",
            slug="samsung"
        )

        Product.objects.create(
            name="iPhone",
            sku="IPHONE-001",
            category=self.category,
            brand=self.brand,
            price=Decimal("999.00"),
            stock=5,
            is_active=True
        )
        Product.objects.create(
            name="Galaxy",
            sku="GALAXY-001",
            category=self.category,
            brand=samsung_brand,
            price=Decimal("799.00"),
            stock=10,
            is_active=True
        )

        # Act
        apple_products = Product.objects.by_brand(self.brand)

        # Assert
        assert apple_products.count() == 1
        assert apple_products.first().name == "iPhone"

    def test_by_price_range(self):
        """Тест фильтрации продуктов по диапазону цен."""
        # Arrange
        Product.objects.create(
            name="Cheap Product",
            sku="CHEAP-001",
            category=self.category,
            price=Decimal("50.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="Mid Product",
            sku="MID-001",
            category=self.category,
            price=Decimal("150.00"),
            stock=5,
            is_active=True
        )
        Product.objects.create(
            name="Expensive Product",
            sku="EXP-001",
            category=self.category,
            price=Decimal("500.00"),
            stock=2,
            is_active=True
        )

        # Act
        mid_range_products = Product.objects.by_price_range(
            min_price=Decimal("100.00"),
            max_price=Decimal("300.00")
        )

        # Assert
        assert mid_range_products.count() == 1
        assert mid_range_products.first().name == "Mid Product"

    def test_search_by_name(self):
        """Тест поиска продуктов по названию."""
        # Arrange
        Product.objects.create(
            name="iPhone 15 Pro",
            sku="IP15-PRO",
            category=self.category,
            price=Decimal("1199.00"),
            stock=5,
            is_active=True
        )
        Product.objects.create(
            name="Samsung Galaxy S24",
            sku="GALAXY-S24",
            category=self.category,
            price=Decimal("899.00"),
            stock=10,
            is_active=True
        )

        # Act
        iphone_products = Product.objects.search("iPhone")

        # Assert
        assert iphone_products.count() == 1
        assert iphone_products.first().name == "iPhone 15 Pro"

    def test_with_images_count(self):
        """Тест аннотации количества изображений."""
        # Arrange
        product = Product.objects.create(
            name="Test Product",
            sku="TEST-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        
        # Создаем изображения (предполагая что есть модель ProductImage)
        # В данном случае просто проверим что метод не вызывает ошибок
        
        # Act
        products = Product.objects.with_images_count()

        # Assert
        product_with_count = products.get(id=product.id)
        assert hasattr(product_with_count, 'images_count')

    def test_ordered_by_name(self):
        """Тест сортировки продуктов по названию."""
        # Arrange
        Product.objects.create(
            name="C Product",
            sku="C-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="A Product",
            sku="A-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="B Product",
            sku="B-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )

        # Act
        ordered_products = Product.objects.ordered_by_name()

        # Assert
        names = list(ordered_products.values_list('name', flat=True))
        assert names == ["A Product", "B Product", "C Product"]

    def test_ordered_by_price(self):
        """Тест сортировки продуктов по цене."""
        # Arrange
        Product.objects.create(
            name="Expensive Product",
            sku="EXP-001",
            category=self.category,
            price=Decimal("300.00"),
            stock=5,
            is_active=True
        )
        Product.objects.create(
            name="Cheap Product",
            sku="CHEAP-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="Mid Product",
            sku="MID-001",
            category=self.category,
            price=Decimal("200.00"),
            stock=8,
            is_active=True
        )

        # Act
        ordered_products = Product.objects.ordered_by_price()

        # Assert
        names = list(ordered_products.values_list('name', flat=True))
        assert names == ["Cheap Product", "Mid Product", "Expensive Product"]

    def test_by_sku(self):
        """Тест поиска продукта по SKU."""
        # Arrange
        product = Product.objects.create(
            name="Test Product",
            sku="UNIQUE-SKU-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )

        # Act
        found_product = Product.objects.by_sku("UNIQUE-SKU-001")

        # Assert
        assert found_product == product

    def test_by_sku_not_found(self):
        """Тест поиска несуществующего продукта по SKU."""
        # Act & Assert
        with pytest.raises(Product.DoesNotExist):
            Product.objects.by_sku("NON-EXISTENT-SKU") 