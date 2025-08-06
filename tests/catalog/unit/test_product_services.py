import pytest
from unittest.mock import Mock, patch
from decimal import Decimal

from apps.catalog.services.product.create_product import (
    CreateProductService,
    ProductAlreadyExistsError,
    CategoryNotAvailableError,
    InvalidPriceError,
)
from apps.catalog.services.product.update_product_price import (
    UpdateProductPriceService,
    ProductNotFoundError,
    InvalidPriceError as PriceInvalidPriceError,
)
from apps.catalog.services.product.bulk_update_products import (
    BulkUpdateProductsService,
    BulkUpdateResult,
)
from apps.catalog.dtos.product_dtos import ProductCreateInDTO, ProductDetailOutDTO
from apps.catalog.domain.entities import Product, ProductId, CategoryId, BrandId, Money


class TestCreateProductService:
    """Тесты для сервиса создания продуктов"""

    def setup_method(self):
        """Настройка тестов"""
        self.product_repo_mock = Mock()
        self.category_repo_mock = Mock()
        self.service = CreateProductService(self.product_repo_mock, self.category_repo_mock)

    def test_create_product_success(self):
        """Тест успешного создания продукта"""
        # Arrange
        price = Money(Decimal('100.00'))
        dto = ProductCreateInDTO(
            name="Test Product",
            sku="TEST001",
            category_id=1,
            price=price,
            stock=50,
            description="Test Description",
            barcode="1234567890"
        )
        
        # Мок репозиториев
        self.product_repo_mock.is_sku_unique.return_value = True
        category_mock = Mock(is_active=True, name="Test Category")
        self.category_repo_mock.get_by_id.return_value = category_mock
        
        created_product = Product(
            id=ProductId(1),
            name="Test Product",
            slug="test-product",
            sku="TEST001",
            description="Test Description",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            price=price,
            sale_price=None,
            cost_price=None,
            stock=50,
            is_active=True,
            attributes=[]
        )
        self.product_repo_mock.create.return_value = created_product

        # Act
        result = self.service.execute(dto)

        # Assert
        assert isinstance(result, ProductDetailOutDTO)
        self.product_repo_mock.is_sku_unique.assert_called_once_with("TEST001")
        self.category_repo_mock.get_by_id.assert_called_once_with(CategoryId(1))
        self.product_repo_mock.create.assert_called_once()

    def test_create_product_duplicate_sku(self):
        """Тест создания продукта с дублирующимся SKU"""
        # Arrange
        dto = ProductCreateInDTO(
            name="Test Product",
            sku="EXISTING001",
            category_id=1,
            price=Money(Decimal('100.00')),
            description="Test Description",
            barcode="1234567890"
        )
        
        self.product_repo_mock.is_sku_unique.return_value = False

        # Act & Assert
        with pytest.raises(ProductAlreadyExistsError):
            self.service.execute(dto)

    def test_create_product_invalid_category(self):
        """Тест создания продукта с неактивной категорией"""
        # Arrange
        dto = ProductCreateInDTO(
            name="Test Product",
            sku="TEST001",
            category_id=1,
            price=Money(Decimal('100.00')),
            description="Test Description",
            barcode="1234567890"
        )
        
        self.product_repo_mock.is_sku_unique.return_value = True
        category_mock = Mock(is_active=False, name="Inactive Category")
        self.category_repo_mock.get_by_id.return_value = category_mock

        # Act & Assert
        with pytest.raises(CategoryNotAvailableError):
            self.service.execute(dto)

    @pytest.mark.parametrize("price,sale_price,cost_price,should_raise", [
        (Money(Decimal('100')), Money(Decimal('80')), Money(Decimal('50')), False),  # Валидные цены
        (Money(Decimal('0')), None, None, True),  # Нулевая цена
        (Money(Decimal('100')), Money(Decimal('120')), None, True),  # sale_price > price
        (Money(Decimal('100')), None, Money(Decimal('150')), True),  # cost_price > price
    ])
    def test_price_validation(self, price, sale_price, cost_price, should_raise):
        """Тест валидации цен"""
        # Arrange
        dto = ProductCreateInDTO(
            name="Test Product",
            sku="TEST001",
            category_id=1,
            price=price,
            sale_price=sale_price,
            cost_price=cost_price,
            description="Test Description",
            barcode="1234567890"
        )
        
        self.product_repo_mock.is_sku_unique.return_value = True
        category_mock = Mock(is_active=True)
        self.category_repo_mock.get_by_id.return_value = category_mock

        # Act & Assert
        if should_raise:
            with pytest.raises(InvalidPriceError):
                self.service.execute(dto)
        else:
            created_product = Product(
                id=ProductId(1),
                name="Test Product",
                slug="test-product",
                sku="TEST001",
                description="Test Description",
                barcode="1234567890",
                category_id=CategoryId(1),
                brand_id=None,
                price=price,
                sale_price=sale_price,
                cost_price=cost_price,
                stock=10,
                is_active=True,
                attributes=[]
            )
            self.product_repo_mock.create.return_value = created_product
            self.service.execute(dto)  # Не должно вызвать исключение


class TestUpdateProductPriceService:
    """Тесты для сервиса обновления цен продукта"""

    def setup_method(self):
        """Настройка тестов"""
        self.product_repo_mock = Mock()
        self.category_repo_mock = Mock()
        self.service = UpdateProductPriceService(self.product_repo_mock, self.category_repo_mock)

    def test_update_price_success(self):
        """Тест успешного обновления цены"""
        # Arrange
        product_id = 1
        new_price = Decimal('150.00')
        
        existing_product = Product(
            id=ProductId(1),
            name="Test Product",
            slug="test-product",
            sku="TEST-1",
            description="Test Description",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('100.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        self.product_repo_mock.get_by_id.return_value = existing_product
        
        updated_product = Product(
            id=ProductId(1),
            name="Test Product",
            slug="test-product",
            sku="TEST-1",
            description="Test Description",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(new_price),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        self.product_repo_mock.update.return_value = updated_product

        # Мокаем категорию
        category_mock = Mock()
        category_mock.name = "Test Category"
        self.category_repo_mock.get_by_id.return_value = category_mock

        # Act
        result = self.service.execute(product_id, price=Money(new_price))

        # Assert
        assert isinstance(result, ProductDetailOutDTO)
        self.product_repo_mock.get_by_id.assert_called_once_with(ProductId(1))
        self.product_repo_mock.update.assert_called_once()
        self.category_repo_mock.get_by_id.assert_called_once_with(CategoryId(1))
        assert result.category_name == "Test Category"

    def test_update_price_product_not_found(self):
        """Тест обновления цены несуществующего продукта"""
        # Arrange
        product_id = 999
        self.product_repo_mock.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ProductNotFoundError):
            self.service.execute(product_id, price=Money(Decimal('100.00')))

    def test_apply_discount(self):
        """Тест применения скидки"""
        # Arrange
        product_id = 1
        discount_percent = Decimal('20')  # 20% скидка
        
        existing_product = Product(
            id=ProductId(1),
            name="Test Product",
            slug="test-product",
            sku="TEST-1",
            description="Test Description",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('100.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        self.product_repo_mock.get_by_id.return_value = existing_product
        
        updated_product = Product(
            id=ProductId(1),
            name="Test Product",
            slug="test-product",
            sku="TEST-1",
            description="Test Description",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('100.00')),
            sale_price=Money(Decimal('80.00')),
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        self.product_repo_mock.update.return_value = updated_product

        # Мокаем категорию
        category_mock = Mock()
        category_mock.name = "Test Category"
        self.category_repo_mock.get_by_id.return_value = category_mock

        # Act
        result = self.service.apply_discount(product_id, discount_percent)

        # Assert
        assert result.sale_price == Decimal('80.00')
        self.product_repo_mock.update.assert_called_once()
        self.category_repo_mock.get_by_id.assert_called_once_with(CategoryId(1))
        assert result.category_name == "Test Category"

    def test_update_price_with_margin(self):
        """Тест обновления цены с маржей"""
        # Arrange
        product_id = 1
        cost_price = Money(Decimal('50.00'))
        margin_percent = Decimal('30')  # 30% маржа
        
        existing_product = Product(
            id=ProductId(1),
            name="Test Product",
            slug="test-product",
            sku="TEST-1",
            description="Test Description",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('100.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        self.product_repo_mock.get_by_id.return_value = existing_product
        
        updated_product = Product(
            id=ProductId(1),
            name="Test Product",
            slug="test-product",
            sku="TEST-1",
            description="Test Description",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('65.00')),
            sale_price=None,
            cost_price=cost_price,
            stock=10,
            is_active=True,
            attributes=[]
        )
        self.product_repo_mock.update.return_value = updated_product

        # Мокаем категорию
        category_mock = Mock()
        category_mock.name = "Test Category"
        self.category_repo_mock.get_by_id.return_value = category_mock

        # Act
        result = self.service.update_price_with_margin(product_id, cost_price, margin_percent)

        # Assert
        assert result.price == Decimal('65.00')
        assert result.cost_price == Decimal('50.00')
        self.product_repo_mock.update.assert_called_once()
        self.category_repo_mock.get_by_id.assert_called_once_with(CategoryId(1))
        assert result.category_name == "Test Category"


class TestBulkUpdateProductsService:
    """Тесты для сервиса массовых операций с продуктами"""

    def setup_method(self):
        """Настройка тестов"""
        self.product_repo_mock = Mock()
        self.category_repo_mock = Mock()
        self.service = BulkUpdateProductsService(self.product_repo_mock, self.category_repo_mock)

    def test_bulk_update_prices_success(self):
        """Тест успешного массового обновления цен"""
        # Arrange
        updates = [
            {"id": 1, "price": Decimal('100.00')},
            {"id": 2, "price": Decimal('200.00')}
        ]
        
        # Мокаем продукты
        product1 = Product(
            id=ProductId(1),
            name="Product 1",
            slug="product-1",
            sku="SKU-1",
            description="Description 1",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('80.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        product2 = Product(
            id=ProductId(2),
            name="Product 2",
            slug="product-2",
            sku="SKU-2",
            description="Description 2",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('150.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        
        self.product_repo_mock.get_by_id.side_effect = [product1, product2]
        
        # Мокаем обновленные продукты
        updated_product1 = Product(
            id=ProductId(1),
            name="Product 1",
            slug="product-1",
            sku="SKU-1",
            description="Description 1",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('100.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        updated_product2 = Product(
            id=ProductId(2),
            name="Product 2",
            slug="product-2",
            sku="SKU-2",
            description="Description 2",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('200.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        
        self.product_repo_mock.update.side_effect = [updated_product1, updated_product2]

        # Act
        result = self.service.bulk_update_prices(updates)

        # Assert
        assert result.success_count == 2
        assert result.failure_count == 0
        assert len(result.failed_items) == 0

    def test_bulk_update_prices_with_failures(self):
        """Тест массового обновления цен с ошибками"""
        # Arrange
        updates = [
            {"id": 1, "price": Decimal('100.00')},
            {"id": 999, "price": Decimal('200.00')}  # Несуществующий продукт
        ]
        
        # Мокаем продукты
        product1 = Product(
            id=ProductId(1),
            name="Product 1",
            slug="product-1",
            sku="SKU-1",
            description="Description 1",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('80.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        
        self.product_repo_mock.get_by_id.side_effect = [product1, None]
        
        # Мокаем обновленный продукт
        updated_product1 = Product(
            id=ProductId(1),
            name="Product 1",
            slug="product-1",
            sku="SKU-1",
            description="Description 1",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('100.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        
        self.product_repo_mock.update.return_value = updated_product1

        # Act
        result = self.service.bulk_update_prices(updates, fail_fast=False)

        # Assert
        assert result.success_count == 1
        assert result.failure_count == 1
        assert len(result.failed_items) == 1
        assert result.failed_items[0]["id"] == 999

    def test_bulk_update_categories(self):
        """Тест массового обновления категорий"""
        # Arrange
        updates = [
            {"id": 1, "category_id": 10},
            {"id": 2, "category_id": 10}
        ]
        
        # Мокаем продукты
        product1 = Product(
            id=ProductId(1),
            name="Product 1",
            slug="product-1",
            sku="SKU-1",
            description="Description 1",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('100.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        product2 = Product(
            id=ProductId(2),
            name="Product 2",
            slug="product-2",
            sku="SKU-2",
            description="Description 2",
            category_id=CategoryId(1),
            brand_id=None,
            price=Money(Decimal('200.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        
        self.product_repo_mock.get_by_id.side_effect = [product1, product2]
        
        # Мокаем категорию
        category = Mock(id=CategoryId(10), is_active=True)
        self.category_repo_mock.get_by_id.return_value = category
        
        # Мокаем обновленные продукты
        updated_product1 = Product(
            id=ProductId(1),
            name="Product 1",
            slug="product-1",
            sku="SKU-1",
            description="Description 1",
            category_id=CategoryId(10),
            brand_id=None,
            price=Money(Decimal('100.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        updated_product2 = Product(
            id=ProductId(2),
            name="Product 2",
            slug="product-2",
            sku="SKU-2",
            description="Description 2",
            category_id=CategoryId(10),
            brand_id=None,
            price=Money(Decimal('200.00')),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True,
            attributes=[]
        )
        
        self.product_repo_mock.update.side_effect = [updated_product1, updated_product2]

        # Act
        result = self.service.bulk_update_categories(updates)

        # Assert
        assert result.success_count == 2
        assert result.failure_count == 0
        assert len(result.failed_items) == 0

    def test_bulk_deactivate(self):
        """Тест массовой деактивации продуктов"""
        # Arrange
        product_ids = [1, 2, 3]
        
        # Мокаем продукты
        products = [
            Product(
                id=ProductId(id),
                name=f"Product {id}",
                slug=f"product-{id}",
                sku=f"SKU-{id}",
                description=f"Description {id}",
                category_id=CategoryId(1),
                brand_id=None,
                price=Money(Decimal('100.00')),
                sale_price=None,
                cost_price=None,
                stock=10,
                is_active=True,
                attributes=[]
            )
            for id in product_ids
        ]
        
        self.product_repo_mock.get_by_id.side_effect = products
        
        # Мокаем деактивированные продукты
        deactivated_products = [
            Product(
                id=ProductId(id),
                name=f"Product {id}",
                slug=f"product-{id}",
                sku=f"SKU-{id}",
                description=f"Description {id}",
                category_id=CategoryId(1),
                brand_id=None,
                price=Money(Decimal('100.00')),
                sale_price=None,
                cost_price=None,
                stock=10,
                is_active=False,
                attributes=[]
            )
            for id in product_ids
        ]
        
        self.product_repo_mock.update.side_effect = deactivated_products

        # Act
        result = self.service.bulk_deactivate(product_ids)

        # Assert
        assert result.success_count == 3
        assert result.failure_count == 0
        assert len(result.failed_items) == 0 