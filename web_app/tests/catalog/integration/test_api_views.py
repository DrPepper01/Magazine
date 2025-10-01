"""Integration тесты для API views catalog."""
import pytest
import json
from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Brand, Product


pytestmark = pytest.mark.django_db


class TestCategoryAPIViews:
    """Тесты для API категорий."""

    @pytest.fixture
    def client(self):
        return APIClient()

    @pytest.fixture
    def sample_category(self):
        return Category.objects.create(
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            is_active=True,
            position=1
        )

    def test_list_categories(self, client):
        """Тест получения списка категорий."""
        # Arrange
        Category.objects.create(
            name="Electronics",
            slug="electronics",
            is_active=True,
            position=1
        )
        Category.objects.create(
            name="Books",
            slug="books",
            is_active=True,
            position=2
        )

        # Act
        response = client.get('/api/categories/')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 2
        assert data[0]['name'] == "Electronics"
        assert data[1]['name'] == "Books"

    def test_retrieve_category(self, client, sample_category):
        """Тест получения отдельной категории."""
        # Act
        response = client.get(f'/api/categories/{sample_category.id}/')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data['name'] == "Electronics"
        assert data['slug'] == "electronics"

    def test_retrieve_category_not_found(self, client):
        """Тест получения несуществующей категории."""
        # Act
        response = client.get('/api/categories/999/')

        # Assert
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_create_category(self, client):
        """Тест создания категории."""
        # Arrange
        data = {
            'name': 'New Category',
            'slug': 'new-category',
            'description': 'A new category',
            'is_active': True,
            'position': 1
        }

        # Act
        response = client.post('/api/categories/', data=data)

        # Assert
        assert response.status_code == status.HTTP_201_CREATED
        response_data = response.json()
        assert response_data['name'] == 'New Category'
        assert Category.objects.count() == 1

    def test_update_category(self, client, sample_category):
        """Тест обновления категории."""
        # Arrange
        data = {
            'name': 'Updated Electronics',
            'description': 'Updated description'
        }

        # Act
        response = client.patch(f'/api/categories/{sample_category.id}/', data=data)

        # Assert
        assert response.status_code == status.HTTP_200_OK
        response_data = response.json()
        assert response_data['name'] == 'Updated Electronics'
        
        sample_category.refresh_from_db()
        assert sample_category.name == 'Updated Electronics'

    def test_delete_category(self, client, sample_category):
        """Тест удаления категории."""
        # Act
        response = client.delete(f'/api/categories/{sample_category.id}/')

        # Assert
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert Category.objects.count() == 0


class TestBrandAPIViews:
    """Тесты для API брендов."""

    @pytest.fixture
    def client(self):
        return APIClient()

    @pytest.fixture
    def sample_brand(self):
        return Brand.objects.create(
            name="Apple",
            slug="apple",
            description="Apple Inc."
        )

    def test_list_brands(self, client):
        """Тест получения списка брендов."""
        # Arrange
        Brand.objects.create(name="Apple", slug="apple")
        Brand.objects.create(name="Samsung", slug="samsung")

        # Act
        response = client.get('/api/brands/')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 2

    def test_retrieve_brand(self, client, sample_brand):
        """Тест получения отдельного бренда."""
        # Act
        response = client.get(f'/api/brands/{sample_brand.id}/')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data['name'] == "Apple"

    def test_create_brand(self, client):
        """Тест создания бренда."""
        # Arrange
        data = {
            'name': 'Google',
            'slug': 'google',
            'description': 'Google LLC'
        }

        # Act
        response = client.post('/api/brands/', data=data)

        # Assert
        assert response.status_code == status.HTTP_201_CREATED
        assert Brand.objects.count() == 1


class TestProductAPIViews:
    """Тесты для API продуктов."""

    @pytest.fixture
    def client(self):
        return APIClient()

    @pytest.fixture
    def sample_category(self):
        return Category.objects.create(
            name="Electronics",
            slug="electronics",
            is_active=True,
            position=1
        )

    @pytest.fixture
    def sample_brand(self):
        return Brand.objects.create(
            name="Apple",
            slug="apple"
        )

    @pytest.fixture
    def sample_product(self, sample_category, sample_brand):
        return Product.objects.create(
            name="iPhone 15",
            slug="iphone-15",
            sku="IP15-001",
            category=sample_category,
            brand=sample_brand,
            price=Decimal("999.00"),
            stock=10,
            is_active=True
        )

    def test_list_products(self, client, sample_product):
        """Тест получения списка продуктов."""
        # Act
        response = client.get('/api/products/')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert 'results' in data
        assert len(data['results']) == 1
        assert data['results'][0]['name'] == "iPhone 15"

    def test_retrieve_product(self, client, sample_product):
        """Тест получения отдельного продукта."""
        # Act
        response = client.get(f'/api/products/{sample_product.id}/')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data['name'] == "iPhone 15"
        assert data['sku'] == "IP15-001"

    def test_create_product(self, client, sample_category, sample_brand):
        """Тест создания продукта."""
        # Arrange
        data = {
            'name': 'iPhone 16',
            'slug': 'iphone-16',
            'sku': 'IP16-001',
            'category': sample_category.id,
            'brand': sample_brand.id,
            'price': '1099.00',
            'stock': 5,
            'is_active': True,
            'description': 'Latest iPhone'
        }

        # Act
        response = client.post('/api/products/', data=data)

        # Assert
        assert response.status_code == status.HTTP_201_CREATED
        response_data = response.json()
        assert response_data['name'] == 'iPhone 16'
        assert Product.objects.count() == 1

    def test_update_product(self, client, sample_product):
        """Тест обновления продукта."""
        # Arrange
        data = {
            'name': 'iPhone 15 Pro',
            'price': '1199.00'
        }

        # Act
        response = client.patch(f'/api/products/{sample_product.id}/', data=data)

        # Assert
        assert response.status_code == status.HTTP_200_OK
        response_data = response.json()
        assert response_data['name'] == 'iPhone 15 Pro'
        
        sample_product.refresh_from_db()
        assert sample_product.name == 'iPhone 15 Pro'
        assert sample_product.price == Decimal('1199.00')

    def test_filter_products_by_category(self, client, sample_category):
        """Тест фильтрации продуктов по категории."""
        # Arrange
        other_category = Category.objects.create(
            name="Books",
            slug="books",
            is_active=True,
            position=2
        )
        
        Product.objects.create(
            name="iPhone 15",
            sku="IP15-001",
            category=sample_category,
            price=Decimal("999.00"),
            stock=10,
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
        response = client.get(f'/api/products/?category={sample_category.id}')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data['count'] == 1
        assert data['results'][0]['name'] == "iPhone 15"

    def test_filter_products_by_price_range(self, client, sample_category):
        """Тест фильтрации продуктов по диапазону цен."""
        # Arrange
        Product.objects.create(
            name="Cheap Product",
            sku="CHEAP-001",
            category=sample_category,
            price=Decimal("50.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="Expensive Product",
            sku="EXP-001",
            category=sample_category,
            price=Decimal("500.00"),
            stock=5,
            is_active=True
        )

        # Act
        response = client.get('/api/products/?min_price=100&max_price=1000')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data['count'] == 1
        assert data['results'][0]['name'] == "Expensive Product"

    def test_search_products(self, client, sample_category):
        """Тест поиска продуктов по названию."""
        # Arrange
        Product.objects.create(
            name="iPhone 15 Pro",
            sku="IP15-PRO",
            category=sample_category,
            price=Decimal("1200.00"),
            stock=5,
            is_active=True
        )
        Product.objects.create(
            name="Samsung Galaxy",
            sku="GALAXY-001",
            category=sample_category,
            price=Decimal("800.00"),
            stock=10,
            is_active=True
        )

        # Act
        response = client.get('/api/products/?search=iPhone')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data['count'] == 1
        assert data['results'][0]['name'] == "iPhone 15 Pro"

    def test_filter_products_in_stock(self, client, sample_category):
        """Тест фильтрации продуктов в наличии."""
        # Arrange
        Product.objects.create(
            name="In Stock Product",
            sku="IN-STOCK-001",
            category=sample_category,
            price=Decimal("100.00"),
            stock=10,
            is_active=True
        )
        Product.objects.create(
            name="Out of Stock Product",
            sku="OUT-001",
            category=sample_category,
            price=Decimal("100.00"),
            stock=0,
            is_active=True
        )

        # Act
        response = client.get('/api/products/?in_stock=true')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data['count'] == 1
        assert data['results'][0]['name'] == "In Stock Product"

    def test_delete_product(self, client, sample_product):
        """Тест удаления продукта."""
        # Act
        response = client.delete(f'/api/products/{sample_product.id}/')

        # Assert
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert Product.objects.count() == 0

    def test_product_validation_errors(self, client, sample_category):
        """Тест валидации при создании продукта."""
        # Arrange - данные с ошибками
        data = {
            'name': '',  # Пустое имя
            'sku': '',   # Пустой SKU
            'category': sample_category.id,
            'price': '-10.00',  # Отрицательная цена
            'stock': -1,        # Отрицательный остаток
        }

        # Act
        response = client.post('/api/products/', data=data)

        # Assert
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        errors = response.json()
        assert 'name' in errors
        assert 'sku' in errors 