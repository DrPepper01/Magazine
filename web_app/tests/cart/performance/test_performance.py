import pytest
import time
from django.db import connection, reset_queries
from django.test.utils import CaptureQueriesContext
from web_app.apps.cart.models import Cart, CartItem
from web_app.apps.cart.repos import DjangoCartRepository
from web_app.apps.catalog.models import Product

pytestmark = pytest.mark.django_db

@pytest.fixture
def products(category, brand):
    """Создаем много товаров для тестов производительности"""
    return [
        Product.objects.create(
            name=f"Product {i}",
            category=category,
            brand=brand,
            price=10.00,
            stock=100
        ) for i in range(100)
    ]

@pytest.fixture
def cart_with_many_items(cart, products):
    """Создаем корзину с множеством товаров"""
    for product in products[:50]:  # Добавляем 50 товаров
        CartItem.objects.create(
            cart=cart,
            product=product,
            quantity=1
        )
    return cart

def test_cart_queries_optimization(cart_with_many_items):
    """Тест оптимизации запросов при получении корзины"""
    repo = DjangoCartRepository()
    
    with CaptureQueriesContext(connection) as context:
        items = repo.list_items(cart_with_many_items)
        list(items)  # Выполняем запрос
        
    # Проверяем количество запросов
    # Должен быть 1 запрос (с select_related)
    assert len(context.captured_queries) == 1
    assert 'SELECT' in context.captured_queries[0]['sql']
    assert 'JOIN' in context.captured_queries[0]['sql']

@pytest.mark.benchmark
def test_add_item_performance(benchmark, cart, product):
    """Тест производительности добавления товара"""
    repo = DjangoCartRepository()
    
    def add_item():
        repo.add_item(cart, product.id, 1)
    
    # Измеряем время выполнения
    result = benchmark(add_item)
    # Должно быть быстрее 10мс
    assert benchmark.stats.stats.mean < 0.01

@pytest.mark.benchmark
def test_cart_total_performance(benchmark, cart_with_many_items):
    """Тест производительности подсчета общей стоимости"""
    repo = DjangoCartRepository()
    
    # Измеряем время выполнения
    result = benchmark(lambda: repo.cart_total(cart_with_many_items))
    # Должно быть быстрее 20мс
    assert benchmark.stats.stats.mean < 0.02

@pytest.mark.parametrize("items_count", [10, 50, 100])
def test_list_items_scaling(cart, products, items_count):
    """Тест масштабируемости получения списка товаров"""
    repo = DjangoCartRepository()
    
    # Добавляем указанное количество товаров
    for product in products[:items_count]:
        CartItem.objects.create(cart=cart, product=product, quantity=1)
    
    start_time = time.time()
    items = repo.list_items(cart)
    list(items)  # Выполняем запрос
    execution_time = time.time() - start_time
    
    # Время должно расти линейно или лучше
    # Для 100 товаров не более 100мс
    assert execution_time < (items_count * 0.001)

def test_bulk_operations_performance(cart, products):
    """Тест производительности массовых операций"""
    items_to_create = [
        CartItem(
            cart=cart,
            product=product,
            quantity=1
        ) for product in products[:50]
    ]
    
    start_time = time.time()
    CartItem.objects.bulk_create(items_to_create)
    bulk_create_time = time.time() - start_time
    
    # Bulk create должен быть быстрее последовательного создания
    sequential_start_time = time.time()
    for product in products[50:60]:  # Создаем только 10 для сравнения
        CartItem.objects.create(
            cart=cart,
            product=product,
            quantity=1
        )
    sequential_create_time = time.time() - sequential_start_time
    
    # Bulk create 50 товаров должен быть быстрее создания 10 товаров последовательно
    assert bulk_create_time < sequential_create_time 