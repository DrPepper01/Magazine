"""Unit тесты для репозиториев catalog."""
import pytest
from decimal import Decimal
from datetime import datetime
from unittest.mock import Mock, patch

from django.core.exceptions import ValidationError
from django.db.models import QuerySet

from apps.catalog.domain.entities import (
    Category, CategoryId, Brand, BrandId, Product, ProductId, Money
)
from apps.catalog.repos import (
    DjangoCategoryRepository, DjangoBrandRepository, DjangoProductRepository
)
from apps.catalog.models import Category as DjangoCategory, Brand as DjangoBrand, Product as DjangoProduct
from apps.catalog.dtos.filter_dtos import ProductFilterInDTO


pytestmark = pytest.mark.django_db


class TestDjangoCategoryRepository:
    """Тесты для DjangoCategoryRepository."""

    def setup_method(self):
        self.repo = DjangoCategoryRepository()

    def test_create_category_success(self):
        """Тест успешного создания категории."""
        # Arrange
        category = Category(
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        # Act
        created_category = self.repo.create(category)

        # Assert
        assert created_category.id is not None
        assert created_category.name == "Electronics"
        assert created_category.slug == "electronics"
        assert DjangoCategory.objects.count() == 1

    def test_get_by_id_existing(self):
        """Тест получения существующей категории по ID."""
        # Arrange
        django_category = DjangoCategory.objects.create(
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            is_active=True,
            position=1
        )

        # Act
        category = self.repo.get_by_id(CategoryId(django_category.id))

        # Assert
        assert category is not None
        assert category.name == "Electronics"
        assert category.id.value == django_category.id

    def test_get_by_id_not_existing(self):
        """Тест получения несуществующей категории."""
        # Act
        category = self.repo.get_by_id(CategoryId(999))

        # Assert
        assert category is None

    def test_list_active_categories(self):
        """Тест получения активных категорий."""
        # Arrange
        DjangoCategory.objects.create(
            name="Active Category",
            slug="active",
            is_active=True,
            position=1
        )
        DjangoCategory.objects.create(
            name="Inactive Category",
            slug="inactive",
            is_active=False,
            position=2
        )

        # Act
        all_categories = self.repo.list_all()

        # Assert
        assert len(all_categories) == 2
        active_categories = [cat for cat in all_categories if cat.is_active]
        assert len(active_categories) == 1
        assert active_categories[0].name == "Active Category"

    def test_update_category_success(self):
        """Тест успешного обновления категории."""
        # Arrange
        django_category = DjangoCategory.objects.create(
            name="Old Name",
            slug="old-name",
            is_active=True,
            position=1
        )
        
        category = Category(
            id=CategoryId(django_category.id),
            name="New Name",
            slug="new-name",
            description="Updated description",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        # Act
        updated_category = self.repo.update(category)

        # Assert
        assert updated_category.name == "New Name"
        assert updated_category.slug == "new-name"
        
        # Проверяем что в БД тоже обновилось
        django_category.refresh_from_db()
        assert django_category.name == "New Name"


class TestDjangoBrandRepository:
    """Тесты для DjangoBrandRepository."""

    def setup_method(self):
        self.repo = DjangoBrandRepository()

    def test_create_brand_success(self):
        """Тест успешного создания бренда."""
        # Arrange
        brand = Brand(
            id=BrandId(1),  # Будет переопределен
            name="Apple",
            slug="apple",
            description="Apple Inc.",
            logo_url=None
        )

        # Act
        created_brand = self.repo.create(brand)

        # Assert
        assert created_brand.id is not None
        assert created_brand.name == "Apple"
        assert created_brand.slug == "apple"
        assert DjangoBrand.objects.count() == 1

    def test_get_by_id_existing(self):
        """Тест получения существующего бренда по ID."""
        # Arrange
        django_brand = DjangoBrand.objects.create(
            name="Apple",
            slug="apple",
            description="Apple Inc."
        )

        # Act
        brand = self.repo.get_by_id(BrandId(django_brand.id))

        # Assert
        assert brand is not None
        assert brand.name == "Apple"
        assert brand.id.value == django_brand.id

    def test_get_by_id_not_existing(self):
        """Тест получения несуществующего бренда."""
        # Act
        brand = self.repo.get_by_id(BrandId(999))

        # Assert
        assert brand is None

    def test_list_all_brands(self):
        """Тест получения всех брендов."""
        # Arrange
        DjangoBrand.objects.create(name="Apple", slug="apple")
        DjangoBrand.objects.create(name="Samsung", slug="samsung")

        # Act
        brands = self.repo.list_all()

        # Assert
        assert len(brands) == 2
        brand_names = [brand.name for brand in brands]
        assert "Apple" in brand_names
        assert "Samsung" in brand_names


class TestDjangoProductRepository:
    """Тесты для DjangoProductRepository."""

    def setup_method(self):
        self.repo = DjangoProductRepository()
        self.category = DjangoCategory.objects.create(
            name="Test Category",
            slug="test-category",
            is_active=True,
            position=1
        )

    def test_create_product_success(self):
        """Тест успешного создания продукта."""
        # Arrange
        product = Product(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(self.category.id),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True
        )

        # Act
        created_product = self.repo.create(product)

        # Assert
        assert created_product.id is not None
        assert created_product.name == "iPhone 15"
        assert created_product.sku == "IP15-001"
        assert DjangoProduct.objects.count() == 1

    def test_get_by_id_existing(self):
        """Тест получения существующего продукта по ID."""
        # Arrange
        django_product = DjangoProduct.objects.create(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            category=self.category,
            price=Decimal("999.00"),
            stock=10,
            is_active=True
        )

        # Act
        product = self.repo.get_by_id(ProductId(django_product.id))

        # Assert
        assert product is not None
        assert product.name == "iPhone 15"
        assert product.id.value == django_product.id

    def test_get_by_id_not_existing(self):
        """Тест получения несуществующего продукта."""
        # Act
        product = self.repo.get_by_id(ProductId(999))

        # Assert
        assert product is None

    def test_get_by_sku_existing(self):
        """Тест получения продукта по SKU."""
        # Arrange
        DjangoProduct.objects.create(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            category=self.category,
            price=Decimal("999.00"),
            stock=10,
            is_active=True
        )

        # Act
        product = self.repo.get_by_sku("IP15-001")

        # Assert
        assert product is not None
        assert product.sku == "IP15-001"

    def test_is_sku_unique_true(self):
        """Тест проверки уникальности SKU - уникальный."""
        # Act
        is_unique = self.repo.is_sku_unique("NEW-SKU")

        # Assert
        assert is_unique is True

    def test_is_sku_unique_false(self):
        """Тест проверки уникальности SKU - не уникальный."""
        # Arrange
        DjangoProduct.objects.create(
            name="iPhone 15",
            slug="iphone-15",
            sku="EXISTING-SKU",
            category=self.category,
            price=Decimal("999.00"),
            stock=10,
            is_active=True
        )

        # Act
        is_unique = self.repo.is_sku_unique("EXISTING-SKU")

        # Assert
        assert is_unique is False

    def test_update_product_success(self):
        """Тест успешного обновления продукта."""
        # Arrange
        django_product = DjangoProduct.objects.create(
            name="Old Name",
            slug="old-name",
            sku="OLD-SKU",
            category=self.category,
            price=Decimal("100.00"),
            stock=5,
            is_active=True
        )
        
        product = Product(
            id=ProductId(django_product.id),
            name="New Name",
            slug="new-name",
            sku="NEW-SKU",
            barcode="1234567890",
            category_id=CategoryId(self.category.id),
            brand_id=None,
            description="Updated description",
            attributes=[],
            price=Money(Decimal("200.00")),
            sale_price=None,
            cost_price=None,
            stock=20,
            is_active=True
        )

        # Act
        updated_product = self.repo.update(product)

        # Assert
        assert updated_product.name == "New Name"
        assert updated_product.sku == "NEW-SKU"
        assert updated_product.price.amount == Decimal("200.00")
        
        # Проверяем что в БД тоже обновилось
        django_product.refresh_from_db()
        assert django_product.name == "New Name"
        assert django_product.price == Decimal("200.00")



    def test_filter_products_by_price_range(self):
        """Тест фильтрации продуктов по диапазону цен."""
        # Arrange
        DjangoProduct.objects.create(
            name="Cheap Product",
            sku="CHEAP-001",
            category=self.category,
            price=Decimal("50.00"),
            stock=10,
            is_active=True
        )
        DjangoProduct.objects.create(
            name="Expensive Product",
            sku="EXP-001",
            category=self.category,
            price=Decimal("500.00"),
            stock=5,
            is_active=True
        )

        filter_dto = ProductFilterInDTO(
            min_price=Decimal("100.00"),
            max_price=Decimal("1000.00")
        )

        # Act
        products, total_count = self.repo.filter(filter_dto)

        # Assert
        assert total_count == 1
        assert len(products) == 1
        assert products[0].name == "Expensive Product"

    def test_filter_products_in_stock(self):
        """Тест фильтрации продуктов в наличии."""
        # Arrange
        DjangoProduct.objects.create(
            name="In Stock Product",
            sku="IN-STOCK-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        DjangoProduct.objects.create(
            name="Out of Stock Product",
            sku="OUT-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=0,
            is_active=True
        )

        filter_dto = ProductFilterInDTO(in_stock=True)

        # Act
        products, total_count = self.repo.filter(filter_dto)

        # Assert
        assert total_count == 1
        assert len(products) == 1
        assert products[0].name == "In Stock Product"

    def test_filter_products_by_search_query(self):
        """Тест фильтрации продуктов по поисковому запросу."""
        # Arrange
        DjangoProduct.objects.create(
            name="iPhone 15 Pro",
            sku="IP15-PRO",
            category=self.category,
            price=Decimal("1200.00"),
            stock=5,
            is_active=True
        )
        DjangoProduct.objects.create(
            name="Samsung Galaxy",
            sku="GALAXY-001",
            category=self.category,
            price=Decimal("800.00"),
            stock=10,
            is_active=True
        )

        filter_dto = ProductFilterInDTO(name="iPhone")

        # Act
        products, total_count = self.repo.filter(filter_dto)

        # Assert
        assert total_count == 1
        assert len(products) == 1
        assert products[0].name == "iPhone 15 Pro"

    def test_filter_products_pagination(self):
        """Тест пагинации при фильтрации продуктов."""
        # Arrange
        for i in range(5):
            DjangoProduct.objects.create(
                name=f"Product {i}",
                sku=f"PROD-{i:03d}",
                category=self.category,
                price=Decimal("100.00"),
                stock=10,
                is_active=True
            )

        filter_dto = ProductFilterInDTO(page=2, per_page=2)

        # Act
        products, total_count = self.repo.filter(filter_dto)

        # Assert
        assert total_count == 5
        assert len(products) == 2  # Вторая страница с 2 элементами на странице

    def test_filter_active_products(self):
        """Тест фильтрации активных продуктов."""
        # Arrange
        DjangoProduct.objects.create(
            name="Active Product",
            sku="ACTIVE-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        DjangoProduct.objects.create(
            name="Inactive Product",
            sku="INACTIVE-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=False
        )

        filter_dto = ProductFilterInDTO(is_active=True)

        # Act
        active_products, total_count = self.repo.filter(filter_dto)

        # Assert
        assert total_count == 1
        assert len(active_products) == 1
        assert active_products[0].name == "Active Product"

    def test_filter_products_by_category(self):
        """Тест фильтрации продуктов по категории."""
        # Arrange
        other_category = DjangoCategory.objects.create(
            name="Other Category",
            slug="other",
            is_active=True,
            position=2
        )
        
        DjangoProduct.objects.create(
            name="Product in Main Category",
            sku="MAIN-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        DjangoProduct.objects.create(
            name="Product in Other Category",
            sku="OTHER-001",
            category=other_category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )

        filter_dto = ProductFilterInDTO(category_id=self.category.id)

        # Act
        products, total_count = self.repo.filter(filter_dto)

        # Assert
        assert total_count == 1
        assert len(products) == 1
        assert products[0].name == "Product in Main Category"

    def test_update_stock_success(self):
        """Тест успешного обновления остатка."""
        # Arrange
        django_product = DjangoProduct.objects.create(
            name="Test Product",
            sku="TEST-001",
            category=self.category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )

        # Act (используем обычный update для изменения stock)
        product = self.repo.get_by_id(ProductId(django_product.id))
        product.stock = 20
        updated_product = self.repo.update(product)

        # Assert
        assert updated_product.stock == 20
        
        # Проверяем что в БД тоже обновилось
        django_product.refresh_from_db()
        assert django_product.stock == 20 