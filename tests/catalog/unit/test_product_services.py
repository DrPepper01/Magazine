"""Unit тесты для сервисов продуктов catalog."""
import pytest
from decimal import Decimal
from unittest.mock import Mock, MagicMock

from apps.catalog.domain.entities import (
    Product, ProductId, Category, CategoryId, Money, ProductAttribute
)
from apps.catalog.dtos import (
    ProductCreateInDTO, ProductDetailOutDTO, ProductUpdateInDTO,
    ProductFilterInDTO
)
from apps.catalog.services.product.create_product import CreateProductService
from apps.catalog.services.product.update_product_price import UpdateProductPriceService
from apps.catalog.services.product.update_product_stock import UpdateProductStockService
from apps.catalog.services.product.search_products import SearchProductsService
from apps.catalog.services.product.deactivate_product import DeactivateProductService


class TestCreateProductService:
    """Тесты для CreateProductService."""

    @pytest.fixture
    def product_repo_mock(self):
        return Mock()

    @pytest.fixture
    def category_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, product_repo_mock, category_repo_mock):
        return CreateProductService(product_repo_mock, category_repo_mock)

    def test_create_product_success(self, service, product_repo_mock, category_repo_mock):
        """Тест успешного создания продукта."""
        # Arrange
        dto = ProductCreateInDTO(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=1,
            brand_id=None,
            description="Latest iPhone",
            price=Decimal("999.00"),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )

        category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronics",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        created_product = Product(
            id=ProductId(1),
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True
        )

        category_repo_mock.get_by_id.return_value = category
        product_repo_mock.is_sku_unique.return_value = True
        product_repo_mock.create.return_value = created_product

        # Act
        result = service.execute(dto)

        # Assert
        assert result.id == 1
        assert result.name == "iPhone 15"
        assert result.sku == "IP15-001"
        product_repo_mock.create.assert_called_once()
        category_repo_mock.get_by_id.assert_called_once_with(CategoryId(1))

    def test_create_product_category_not_found(self, service, category_repo_mock):
        """Тест создания продукта с несуществующей категорией."""
        # Arrange
        dto = ProductCreateInDTO(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=999,
            brand_id=None,
            description="Latest iPhone",
            price=Decimal("999.00"),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )

        category_repo_mock.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ValueError, match="Категория с ID 999 не найдена"):
            service.execute(dto)

    def test_create_product_sku_not_unique(self, service, product_repo_mock, category_repo_mock):
        """Тест создания продукта с неуникальным SKU."""
        # Arrange
        dto = ProductCreateInDTO(
            name="iPhone 15",
            slug="iphone-15",
            sku="EXISTING-SKU",
            barcode="1234567890",
            category_id=1,
            brand_id=None,
            description="Latest iPhone",
            price=Decimal("999.00"),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )

        category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronics",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.return_value = category
        product_repo_mock.is_sku_unique.return_value = False

        # Act & Assert
        with pytest.raises(ValueError, match="SKU 'EXISTING-SKU' уже существует"):
            service.execute(dto)


class TestUpdateProductPriceService:
    """Тесты для UpdateProductPriceService."""

    @pytest.fixture
    def product_repo_mock(self):
        return Mock()

    @pytest.fixture
    def category_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, product_repo_mock, category_repo_mock):
        return UpdateProductPriceService(product_repo_mock, category_repo_mock)

    def test_update_price_success(self, service, product_repo_mock):
        """Тест успешного обновления цены."""
        # Arrange
        dto = ProductUpdateInDTO(
            product_id=1,
            price=Decimal("1099.00"),
            sale_price=Decimal("999.00"),
            cost_price=None
        )

        existing_product = Product(
            id=ProductId(1),
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True
        )

        updated_product = Product(
            id=ProductId(1),
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("1099.00")),
            sale_price=Money(Decimal("999.00")),
            cost_price=None,
            stock=10,
            is_active=True
        )

        product_repo_mock.get_by_id.return_value = existing_product
        product_repo_mock.update.return_value = updated_product

        # Act
        result = service.execute(dto)

        # Assert
        assert result.price == Decimal("1099.00")
        assert result.sale_price == Decimal("999.00")
        product_repo_mock.update.assert_called_once()

    def test_update_price_product_not_found(self, service, product_repo_mock):
        """Тест обновления цены несуществующего продукта."""
        # Arrange
        dto = ProductUpdateInDTO(
            product_id=999,
            price=Decimal("1099.00"),
            sale_price=None,
            cost_price=None
        )

        product_repo_mock.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ValueError, match="Продукт с ID 999 не найден"):
            service.execute(dto)


class TestUpdateProductStockService:
    """Тесты для UpdateProductStockService."""

    @pytest.fixture
    def product_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, product_repo_mock):
        return UpdateProductStockService(product_repo_mock)

    def test_update_stock_success(self, service, product_repo_mock):
        """Тест успешного обновления остатка."""
        # Arrange
        dto = ProductUpdateInDTO(product_id=1, new_stock=20)

        existing_product = Product(
            id=ProductId(1),
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True
        )

        updated_product = Product(
            id=ProductId(1),
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=20,
            is_active=True
        )

        product_repo_mock.get_by_id.return_value = existing_product
        product_repo_mock.update.return_value = updated_product

        # Act
        result = service.execute(dto)

        # Assert
        assert result.stock == 20
        product_repo_mock.update.assert_called_once()

    def test_update_stock_negative_value(self, service, product_repo_mock):
        """Тест обновления остатка с отрицательным значением."""
        # Arrange
        dto = ProductUpdateInDTO(product_id=1, new_stock=-5)

        existing_product = Product(
            id=ProductId(1),
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True
        )

        product_repo_mock.get_by_id.return_value = existing_product

        # Act & Assert
        with pytest.raises(ValueError, match="Остаток не может быть отрицательным"):
            service.execute(dto)


class TestSearchProductsService:
    """Тесты для SearchProductsService."""

    @pytest.fixture
    def product_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, product_repo_mock):
        return SearchProductsService(product_repo_mock)

    def test_search_products_success(self, service, product_repo_mock):
        """Тест успешного поиска продуктов."""
        # Arrange
        dto = ProductFilterInDTO(
            query="iPhone",
            category_id=None,
            min_price=None,
            max_price=None,
            in_stock=True,
            is_active=True,
            page=1,
            per_page=20
        )

        products = [
            Product(
                id=ProductId(1),
                name="iPhone 15",
                slug="iphone-15",
                sku="IP15-001",
                barcode="1234567890",
                category_id=CategoryId(1),
                brand_id=None,
                description="Latest iPhone",
                attributes=[],
                price=Money(Decimal("999.00")),
                sale_price=None,
                cost_price=None,
                stock=10,
                is_active=True
            )
        ]

        product_repo_mock.filter.return_value = (products, 1)

        # Act
        result = service.execute(dto)

        # Assert
        assert result.total_count == 1
        assert len(result.products) == 1
        assert result.products[0].name == "iPhone 15"
        product_repo_mock.filter.assert_called_once()


class TestDeactivateProductService:
    """Тесты для DeactivateProductService."""

    @pytest.fixture
    def product_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, product_repo_mock):
        return DeactivateProductService(product_repo_mock)

    def test_deactivate_product_success(self, service, product_repo_mock):
        """Тест успешной деактивации продукта."""
        # Arrange
        product_id = 1

        existing_product = Product(
            id=ProductId(1),
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            category=Mock(name="Electronics")
        )

        deactivated_product = Product(
            id=ProductId(1),
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=False,
            category=Mock(name="Electronics")
        )

        product_repo_mock.get_by_id.return_value = existing_product
        product_repo_mock.update.return_value = deactivated_product

        # Act
        result = service.execute(product_id)

        # Assert
        assert result.is_active is False
        product_repo_mock.update.assert_called_once()

    def test_deactivate_product_not_found(self, service, product_repo_mock):
        """Тест деактивации несуществующего продукта."""
        # Arrange
        product_id = 999
        product_repo_mock.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ValueError, match="Продукт с ID 999 не найден"):
            service.execute(product_id)

    def test_deactivate_already_inactive_product(self, service, product_repo_mock):
        """Тест деактивации уже неактивного продукта."""
        # Arrange
        product_id = 1

        existing_product = Product(
            id=ProductId(1),
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=False
        )

        product_repo_mock.get_by_id.return_value = existing_product

        # Act & Assert
        with pytest.raises(ValueError, match="Продукт уже неактивен"):
            service.execute(product_id) 