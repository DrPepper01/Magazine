import pytest
import json
from decimal import Decimal
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status

from apps.catalog.models import Category as DjangoCategory, Product as DjangoProduct
from apps.users.models import CustomUser


@pytest.mark.django_db
class TestCategoryAPI:
    """Интеграционные тесты API категорий"""

    def setup_method(self):
        """Настройка тестов"""
        self.client = APIClient()
        # Создаем тестового пользователя (если нужна авторизация)
        # self.user = CustomUser.objects.create_user(username='test', password='test')
        # self.client.force_authenticate(user=self.user)

    def test_create_category_success(self):
        """Тест успешного создания категории"""
        # Arrange
        url = reverse('category-list')
        data = {
            'name': 'Test Category',
            'slug': 'test-category',
            'description': 'Test description',
            'is_active': True
        }

        # Act
        response = self.client.post(url, data, format='json')

        # Assert
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'Test Category'
        assert response.data['slug'] == 'test-category'
        
        # Проверяем что категория создалась в БД
        assert DjangoCategory.objects.filter(name='Test Category').exists()

    def test_create_category_duplicate_name(self):
        """Тест создания категории с дублирующимся именем"""
        # Arrange
        DjangoCategory.objects.create(name='Existing Category', slug='existing')
        
        url = reverse('category-list')
        data = {
            'name': 'Existing Category',
            'slug': 'another-slug'
        }

        # Act
        response = self.client.post(url, data, format='json')

        # Assert
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data

    def test_list_categories(self):
        """Тест получения списка категорий"""
        # Arrange
        DjangoCategory.objects.create(name='Category 1', slug='cat1', is_active=True)
        DjangoCategory.objects.create(name='Category 2', slug='cat2', is_active=True)
        DjangoCategory.objects.create(name='Inactive', slug='inactive', is_active=False)
        
        url = reverse('category-list')

        # Act
        response = self.client.get(url)

        # Assert
        assert response.status_code == status.HTTP_200_OK
        # По умолчанию должны возвращаться только активные категории
        assert len(response.data) == 2

    def test_update_category(self):
        """Тест обновления категории"""
        # Arrange
        category = DjangoCategory.objects.create(name='Old Name', slug='old-name')
        
        url = reverse('category-detail', kwargs={'pk': category.id})
        data = {
            'name': 'New Name',
            'description': 'Updated description'
        }

        # Act
        response = self.client.put(url, data, format='json')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == 'New Name'
        
        # Проверяем обновление в БД
        category.refresh_from_db()
        assert category.name == 'New Name'

    def test_category_tree(self):
        """Тест получения дерева категорий"""
        # Arrange
        parent = DjangoCategory.objects.create(name='Parent', slug='parent')
        child = DjangoCategory.objects.create(
            name='Child', 
            slug='child', 
            parent=parent
        )
        
        url = reverse('category-tree')

        # Act
        response = self.client.get(url)

        # Assert
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
        # Проверяем структуру дерева
        parent_data = next(item for item in response.data if item['id'] == parent.id)
        assert parent_data['children_count'] == 1


@pytest.mark.django_db
class TestProductAPI:
    """Интеграционные тесты API продуктов"""

    def setup_method(self):
        """Настройка тестов"""
        self.client = APIClient()
        # Создаем тестовую категорию
        self.category = DjangoCategory.objects.create(
            name='Test Category',
            slug='test-category',
            is_active=True
        )

    def test_create_product_success(self):
        """Тест успешного создания продукта"""
        # Arrange
        url = reverse('product-list')
        data = {
            'name': 'Test Product',
            'sku': 'TEST001',
            'category_id': self.category.id,
            'price': '100.00',
            'stock': 50,
            'is_active': True
        }

        # Act
        response = self.client.post(url, data, format='json')

        # Assert
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'Test Product'
        assert response.data['sku'] == 'TEST001'
        assert Decimal(response.data['price']) == Decimal('100.00')
        
        # Проверяем что продукт создался в БД
        assert DjangoProduct.objects.filter(sku='TEST001').exists()

    def test_create_product_duplicate_sku(self):
        """Тест создания продукта с дублирующимся SKU"""
        # Arrange
        DjangoProduct.objects.create(
            name='Existing Product',
            sku='EXISTING001',
            category=self.category,
            price=Decimal('50.00')
        )
        
        url = reverse('product-list')
        data = {
            'name': 'New Product',
            'sku': 'EXISTING001',
            'category_id': self.category.id,
            'price': '100.00'
        }

        # Act
        response = self.client.post(url, data, format='json')

        # Assert
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data

    def test_list_products_with_filters(self):
        """Тест получения списка продуктов с фильтрами"""
        # Arrange
        DjangoProduct.objects.create(
            name='Product 1',
            sku='PROD001',
            category=self.category,
            price=Decimal('100.00'),
            stock=10
        )
        DjangoProduct.objects.create(
            name='Product 2',
            sku='PROD002',
            category=self.category,
            price=Decimal('200.00'),
            stock=0
        )
        
        url = reverse('product-list')

        # Act - фильтр по наличию на складе
        response = self.client.get(url, {'in_stock': 'true'})

        # Assert
        assert response.status_code == status.HTTP_200_OK
        assert response.data['total_items'] == 1
        assert response.data['items'][0]['stock'] > 0

    def test_update_product_price(self):
        """Тест обновления цены продукта"""
        # Arrange
        product = DjangoProduct.objects.create(
            name='Test Product',
            sku='TEST001',
            category=self.category,
            price=Decimal('100.00')
        )
        
        url = reverse('product-update-price', kwargs={'pk': product.id})
        data = {
            'price': '150.00',
            'sale_price': '120.00'
        }

        # Act
        response = self.client.post(url, data, format='json')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        assert Decimal(response.data['price']) == Decimal('150.00')
        assert Decimal(response.data['sale_price']) == Decimal('120.00')

    def test_deactivate_product(self):
        """Тест деактивации продукта"""
        # Arrange
        product = DjangoProduct.objects.create(
            name='Test Product',
            sku='TEST001',
            category=self.category,
            price=Decimal('100.00'),
            is_active=True
        )
        
        url = reverse('product-deactivate', kwargs={'pk': product.id})
        data = {'reason': 'Test deactivation'}

        # Act
        response = self.client.post(url, data, format='json')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        assert response.data['is_active'] is False
        
        # Проверяем в БД
        product.refresh_from_db()
        assert not product.is_active

    def test_bulk_update_prices(self):
        """Тест массового обновления цен"""
        # Arrange
        product1 = DjangoProduct.objects.create(
            name='Product 1',
            sku='PROD001',
            category=self.category,
            price=Decimal('100.00')
        )
        product2 = DjangoProduct.objects.create(
            name='Product 2',
            sku='PROD002',
            category=self.category,
            price=Decimal('200.00')
        )
        
        url = reverse('product-bulk-update-prices')
        data = {
            'updates': [
                {'id': product1.id, 'price': '150.00'},
                {'id': product2.id, 'price': '250.00'}
            ],
            'fail_fast': False
        }

        # Act
        response = self.client.post(url, data, format='json')

        # Assert
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success_count'] == 2
        assert response.data['failure_count'] == 0

    def test_inventory_report(self):
        """Тест получения отчета по инвентаризации"""
        # Arrange
        DjangoProduct.objects.create(
            name='In Stock Product',
            sku='STOCK001',
            category=self.category,
            price=Decimal('100.00'),
            stock=50
        )
        DjangoProduct.objects.create(
            name='Out of Stock Product',
            sku='NOSTOCK001',
            category=self.category,
            price=Decimal('100.00'),
            stock=0
        )
        
        url = reverse('product-inventory-report')

        # Act
        response = self.client.get(url, {
            'low_stock_threshold': 10,
            'overstock_threshold': 100
        })

        # Assert
        assert response.status_code == status.HTTP_200_OK
        assert 'summary' in response.data
        assert 'items' in response.data
        assert response.data['summary']['total_products'] == 2
        assert response.data['summary']['out_of_stock_products'] == 1

    def test_low_stock_products(self):
        """Тест получения продуктов с низкими остатками"""
        # Arrange
        DjangoProduct.objects.create(
            name='Low Stock Product',
            sku='LOW001',
            category=self.category,
            price=Decimal('100.00'),
            stock=5  # Ниже порога 10
        )
        DjangoProduct.objects.create(
            name='Normal Stock Product',
            sku='NORMAL001',
            category=self.category,
            price=Decimal('100.00'),
            stock=50
        )
        
        url = reverse('product-low-stock')

        # Act
        response = self.client.get(url, {'threshold': 10})

        # Assert
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['stock'] <= 10


@pytest.mark.django_db
class TestProductImageAPI:
    """Интеграционные тесты API изображений продуктов"""

    def setup_method(self):
        """Настройка тестов"""
        self.client = APIClient()
        # Создаем тестовые данные
        self.category = DjangoCategory.objects.create(
            name='Test Category',
            slug='test-category'
        )
        self.product = DjangoProduct.objects.create(
            name='Test Product',
            sku='TEST001',
            category=self.category,
            price=Decimal('100.00')
        )

    def test_list_product_images(self):
        """Тест получения списка изображений продукта"""
        # Arrange
        url = reverse('product-image-list')

        # Act
        response = self.client.get(url, {'product_id': self.product.id})

        # Assert
        assert response.status_code == status.HTTP_200_OK
        assert isinstance(response.data, list)

    def test_create_product_image_missing_product_id(self):
        """Тест создания изображения без указания product_id"""
        # Arrange
        url = reverse('product-image-list')
        # Не передаем product_id

        # Act
        response = self.client.post(url, {}, format='json')

        # Assert
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'product_id' in response.data['error']

    # Примечание: Тесты загрузки файлов требуют дополнительной настройки
    # и создания тестовых изображений 