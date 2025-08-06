import pytest
from model_bakery import baker
from apps.catalog.models import Category, Brand, Product, ProductImage

pytestmark = pytest.mark.django_db


def test_category_str():
    category = baker.make(Category, name="Electronics")
    assert str(category) == "Electronics"


def test_category_slug_autogeneration():
    category = Category.objects.create(name="Smart Home")
    assert category.slug == "smart-home"


def test_category_with_parent():
    parent = baker.make(Category, name="Electronics")
    child = baker.make(Category, name="Laptops", parent=parent)
    assert child.parent == parent
    assert parent.children.filter(id=child.id).exists()


def test_brand_str():
    brand = baker.make(Brand, name="Samsung")
    assert str(brand) == "Samsung"


def test_brand_slug_autogeneration():
    brand = Brand.objects.create(name="Sony")
    assert brand.slug == "sony"


def test_product_str():
    product = baker.make(Product, name="iPhone 13")
    assert str(product) == "iPhone 13"


def test_product_slug_autogeneration():
    product = Product.objects.create(
        name="Macbook Pro",
        category=baker.make(Category),
        price=1999.99,
        stock=10
    )
    assert product.slug == "macbook-pro"


def test_product_category_and_brand_relationships():
    category = baker.make(Category)
    brand = baker.make(Brand)
    product = baker.make(Product, category=category, brand=brand)
    assert product.category == category
    assert product.brand == brand
    assert category.products.filter(id=product.id).exists()
    assert brand.products.filter(id=product.id).exists()


def test_productimage_str():
    image = baker.make(ProductImage)
    assert str(image) == f"Image for {image.product.name}"


def test_product_has_images():
    product = baker.make(Product)
    images = baker.make(ProductImage, product=product, _quantity=3)
    assert product.images.count() == 3
