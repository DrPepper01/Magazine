"""Unit тесты для доменных сущностей catalog."""
import pytest
from decimal import Decimal
from datetime import datetime

from apps.catalog.domain.entities import (
    Category, CategoryId, Brand, BrandId, Product, ProductId,
    ProductAttribute, ProductImage, Money
)


class TestCategoryId:
    """Тесты для CategoryId Value Object."""

    def test_valid_category_id(self):
        """Тест создания валидного CategoryId."""
        category_id = CategoryId(1)
        assert category_id.value == 1

    def test_invalid_category_id_zero(self):
        """Тест что CategoryId не может быть нулем."""
        with pytest.raises(ValueError, match="ID категории должен быть положительным целым числом"):
            CategoryId(0)

    def test_invalid_category_id_negative(self):
        """Тест что CategoryId не может быть отрицательным."""
        with pytest.raises(ValueError, match="ID категории должен быть положительным целым числом"):
            CategoryId(-1)

    def test_invalid_category_id_not_int(self):
        """Тест что CategoryId должен быть целым числом."""
        with pytest.raises(ValueError, match="ID категории должен быть положительным целым числом"):
            CategoryId("1")


class TestCategory:
    """Тесты для Category Entity."""

    def test_valid_category(self):
        """Тест создания валидной категории."""
        category = Category(
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )
        assert category.name == "Electronics"
        assert category.slug == "electronics"
        assert category.is_active is True

    def test_category_empty_name(self):
        """Тест что имя категории не может быть пустым."""
        with pytest.raises(ValueError, match="Имя категории не может быть пустым"):
            Category(
                name="",
                slug="electronics",
                description="Electronic devices",
                parent_id=None,
                is_active=True,
                position=1,
                icon_url=None
            )

    def test_category_empty_slug(self):
        """Тест что slug категории не может быть пустым."""
        with pytest.raises(ValueError, match="Slug категории не может быть пустым"):
            Category(
                name="Electronics",
                slug="",
                description="Electronic devices",
                parent_id=None,
                is_active=True,
                position=1,
                icon_url=None
            )


class TestBrandId:
    """Тесты для BrandId Value Object."""

    def test_valid_brand_id(self):
        """Тест создания валидного BrandId."""
        brand_id = BrandId(1)
        assert brand_id.value == 1

    def test_invalid_brand_id_zero(self):
        """Тест что BrandId не может быть нулем."""
        with pytest.raises(ValueError, match="ID бренда должен быть положительным целым числом"):
            BrandId(0)


class TestBrand:
    """Тесты для Brand Entity."""

    def test_valid_brand(self):
        """Тест создания валидного бренда."""
        brand = Brand(
            id=BrandId(1),
            name="Apple",
            slug="apple",
            description="Apple Inc.",
            logo_url=None
        )
        assert brand.name == "Apple"
        assert brand.slug == "apple"

    def test_brand_empty_name(self):
        """Тест что имя бренда не может быть пустым."""
        with pytest.raises(ValueError, match="Имя бренда не может быть пустым"):
            Brand(
                id=BrandId(1),
                name="",
                slug="apple",
                description="Apple Inc.",
                logo_url=None
            )


class TestProductId:
    """Тесты для ProductId Value Object."""

    def test_valid_product_id(self):
        """Тест создания валидного ProductId."""
        product_id = ProductId(1)
        assert product_id.value == 1

    def test_invalid_product_id_zero(self):
        """Тест что ProductId не может быть нулем."""
        with pytest.raises(ValueError, match="ID продукта должен быть положительным целым числом"):
            ProductId(0)


class TestProductAttribute:
    """Тесты для ProductAttribute Value Object."""

    def test_valid_product_attribute(self):
        """Тест создания валидного атрибута продукта."""
        attr = ProductAttribute(name="Color", value="Red")
        assert attr.name == "Color"
        assert attr.value == "Red"

    def test_empty_name(self):
        """Тест что имя атрибута не может быть пустым."""
        with pytest.raises(ValueError, match="Имя и значение атрибута не могут быть пустыми"):
            ProductAttribute(name="", value="Red")

    def test_empty_value(self):
        """Тест что значение атрибута не может быть пустым."""
        with pytest.raises(ValueError, match="Имя и значение атрибута не могут быть пустыми"):
            ProductAttribute(name="Color", value="")


class TestProductImage:
    """Тесты для ProductImage Entity."""

    def test_valid_product_image(self):
        """Тест создания валидного изображения продукта."""
        image = ProductImage(
            id=1,
            url="https://example.com/image.jpg",
            alt_text="Product image",
            position=1,
            is_primary=True
        )
        assert image.id == 1
        assert image.url == "https://example.com/image.jpg"
        assert image.is_primary is True


class TestMoney:
    """Тесты для Money Value Object."""

    def test_valid_money(self):
        """Тест создания валидного объекта Money."""
        money = Money(Decimal("100.00"))
        assert money.amount == Decimal("100.00")
        assert money.currency == "KZT"

    def test_money_with_custom_currency(self):
        """Тест создания Money с кастомной валютой."""
        money = Money(Decimal("100.00"), "USD")
        assert money.amount == Decimal("100.00")
        assert money.currency == "USD"

    def test_negative_amount(self):
        """Тест что сумма не может быть отрицательной."""
        with pytest.raises(ValueError, match="Цена не может быть отрицательной"):
            Money(Decimal("-10.00"))

    def test_auto_convert_to_decimal(self):
        """Тест автоматической конвертации в Decimal."""
        money = Money(100)
        assert money.amount == Decimal("100")
        assert isinstance(money.amount, Decimal)


class TestProduct:
    """Тесты для Product Aggregate Root."""

    def test_valid_product(self):
        """Тест создания валидного продукта."""
        product = Product(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=BrandId(1),
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True
        )
        assert product.name == "iPhone 15"
        assert product.price.amount == Decimal("999.00")
        assert product.is_active is True

    def test_product_empty_name(self):
        """Тест что имя продукта не может быть пустым."""
        with pytest.raises(ValueError, match="Имя продукта не может быть пустым"):
            Product(
                name="",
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

    def test_product_zero_price(self):
        """Тест что цена не может быть нулевой."""
        with pytest.raises(ValueError, match="Цена должна быть больше нуля"):
            Product(
                name="iPhone 15",
                slug="iphone-15",
                sku="IP15-001",
                barcode="1234567890",
                category_id=CategoryId(1),
                brand_id=None,
                description="Latest iPhone",
                attributes=[],
                price=Money(Decimal("0")),
                sale_price=None,
                cost_price=None,
                stock=10,
                is_active=True
            )

    def test_product_negative_stock(self):
        """Тест что остаток не может быть отрицательным."""
        with pytest.raises(ValueError, match="Остаток не может быть отрицательным"):
            Product(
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
                stock=-1,
                is_active=True
            )

    def test_product_sale_price_higher_than_price(self):
        """Тест что цена распродажи не может быть выше обычной цены."""
        with pytest.raises(ValueError, match="Цена распродажи должна быть меньше обычной цены"):
            Product(
                name="iPhone 15",
                slug="iphone-15",
                sku="IP15-001",
                barcode="1234567890",
                category_id=CategoryId(1),
                brand_id=None,
                description="Latest iPhone",
                attributes=[],
                price=Money(Decimal("999.00")),
                sale_price=Money(Decimal("1099.00")),
                cost_price=None,
                stock=10,
                is_active=True
            )

    def test_product_is_available(self):
        """Тест проверки доступности товара."""
        product = Product(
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
        assert product.is_available() is True

    def test_product_not_available_inactive(self):
        """Тест что неактивный товар недоступен."""
        product = Product(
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
        assert product.is_available() is False

    def test_product_not_available_out_of_stock(self):
        """Тест что товар без остатка недоступен."""
        product = Product(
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
            stock=0,
            is_active=True
        )
        assert product.is_available() is False

    def test_product_is_on_sale(self):
        """Тест проверки наличия скидки."""
        product = Product(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=Money(Decimal("899.00")),
            cost_price=None,
            stock=10,
            is_active=True
        )
        assert product.is_on_sale() is True

    def test_product_get_current_price_with_sale(self):
        """Тест получения актуальной цены со скидкой."""
        product = Product(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("999.00")),
            sale_price=Money(Decimal("899.00")),
            cost_price=None,
            stock=10,
            is_active=True
        )
        assert product.get_current_price().amount == Decimal("899.00")

    def test_product_get_current_price_without_sale(self):
        """Тест получения актуальной цены без скидки."""
        product = Product(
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
        assert product.get_current_price().amount == Decimal("999.00")

    def test_product_calculate_margin(self):
        """Тест расчета маржи."""
        product = Product(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Money(Decimal("1000.00")),
            sale_price=None,
            cost_price=Money(Decimal("500.00")),
            stock=10,
            is_active=True
        )
        margin = product.calculate_margin()
        assert margin == Decimal("100.00")  # (1000 - 500) / 500 * 100

    def test_product_calculate_margin_no_cost_price(self):
        """Тест расчета маржи без себестоимости."""
        product = Product(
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
        margin = product.calculate_margin()
        assert margin is None

    def test_product_auto_convert_decimal_to_money(self):
        """Тест автоматической конвертации Decimal в Money."""
        product = Product(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            barcode="1234567890",
            category_id=CategoryId(1),
            brand_id=None,
            description="Latest iPhone",
            attributes=[],
            price=Decimal("999.00"),  # Передаем Decimal, должно конвертироваться в Money
            sale_price=None,
            cost_price=None,
            stock=10,
            is_active=True
        )
        assert isinstance(product.price, Money)
        assert product.price.amount == Decimal("999.00") 