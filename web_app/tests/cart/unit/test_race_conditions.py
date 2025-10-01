"""Unit-тесты для race conditions в cart management."""
import pytest
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from unittest.mock import patch
from django.db import transaction

from apps.cart.services import add_item_to_cart
from apps.cart.dtos import AddItemInDTO
from apps.cart.exceptions import InsufficientStockError
from apps.catalog.models import Product


@pytest.mark.django_db
class TestAddItemRaceConditions:
    """Тесты для race conditions при добавлении товаров в корзину."""
    
    def test_concurrent_add_item_with_limited_stock(self, user, category, brand):
        """
        Тест race condition: два запроса одновременно пытаются добавить товар при остатке = 1.
        
        Один из запросов должен получить InsufficientStockError из-за транзакционной защиты.
        """
        # Создаем товар с ограниченным остатком
        product = Product.objects.create(
            name="Limited Stock Product",
            category=category,
            brand=brand,
            price=100.00,
            stock=1,  # Критически важно: остаток = 1
            is_active=True
        )
        
        # Счетчики для результатов
        success_count = 0
        error_count = 0
        results = []
        
        def add_item_worker():
            """Функция для выполнения в отдельном потоке."""
            try:
                dto = AddItemInDTO(
                    cart_id=None,  # Создаем новую корзину для каждого запроса
                    product_id=product.id,
                    quantity=1,
                    user_id=user.id,
                    session_key=None
                )
                
                # Небольшая задержка для увеличения вероятности race condition
                time.sleep(0.01)
                
                cart = add_item_to_cart.handle(dto)
                return {"status": "success", "cart": cart}
                
            except InsufficientStockError as e:
                return {"status": "error", "error": str(e)}
            except Exception as e:
                return {"status": "unexpected_error", "error": str(e)}
        
        # Запускаем два потока одновременно
        with ThreadPoolExecutor(max_workers=2) as executor:
            # Отправляем оба запроса практически одновременно
            future1 = executor.submit(add_item_worker)
            future2 = executor.submit(add_item_worker)
            
            # Собираем результаты
            for future in as_completed([future1, future2]):
                result = future.result()
                results.append(result)
                
                if result["status"] == "success":
                    success_count += 1
                elif result["status"] == "error":
                    error_count += 1
        
        # Проверяем результаты
        assert len(results) == 2, "Должно быть ровно 2 результата"
        
        # Ровно один запрос должен быть успешным, другой - с ошибкой
        assert success_count == 1, f"Ожидался 1 успешный запрос, получен {success_count}"
        assert error_count == 1, f"Ожидалась 1 ошибка недостатка остатков, получено {error_count}"
        
        # Проверяем что остаток товара стал 0
        product.refresh_from_db()
        assert product.stock == 0, "Остаток товара должен стать 0 после успешного добавления"
        
        # Проверяем что ошибка правильного типа
        error_result = next(r for r in results if r["status"] == "error")
        assert "available in stock" in error_result["error"]
        
    def test_concurrent_add_same_item_to_same_cart(self, user, category, brand):
        """
        Тест race condition: два запроса одновременно пытаются добавить 
        один товар в одну корзину.
        """
        # Создаем товар с достаточным остатком
        product = Product.objects.create(
            name="Same Cart Product",
            category=category,
            brand=brand,
            price=50.00,
            stock=10,
            is_active=True
        )
        
        # Создаем корзину заранее
        from apps.cart.models import Cart
        cart = Cart.objects.create(user=user)
        
        results = []
        
        def add_to_same_cart_worker():
            """Добавляем товар в одну и ту же корзину."""
            try:
                dto = AddItemInDTO(
                    cart_id=cart.id,
                    product_id=product.id,
                    quantity=1,
                    user_id=user.id,
                    session_key=None
                )
                
                time.sleep(0.01)  # Небольшая задержка для race condition
                
                result_cart = add_item_to_cart.handle(dto)
                return {"status": "success", "cart": result_cart}
                
            except Exception as e:
                return {"status": "error", "error": str(e)}
        
        # Запускаем два потока
        with ThreadPoolExecutor(max_workers=2) as executor:
            future1 = executor.submit(add_to_same_cart_worker)
            future2 = executor.submit(add_to_same_cart_worker)
            
            for future in as_completed([future1, future2]):
                results.append(future.result())
        
        # Проверяем что оба запроса успешны
        success_results = [r for r in results if r["status"] == "success"]
        assert len(success_results) == 2, "Оба запроса должны быть успешными"
        
        # Проверяем что в корзине теперь 2 единицы товара
        # (или одна позиция с quantity=2, в зависимости от логики)
        final_cart = success_results[0]["cart"]
        
        # Находим позицию с нашим товаром
        product_items = [item for item in final_cart.items if item.product_id == product.id]
        assert len(product_items) >= 1, "Товар должен присутствовать в корзине"
        
        total_quantity = sum(item.quantity for item in product_items)
        assert total_quantity == 2, f"Общее количество должно быть 2, получено {total_quantity}"
        
    def test_concurrent_stock_depletion_multiple_users(self, user, category, brand):
        """
        Тест множественного race condition: 3 пользователя пытаются 
        купить товар при остатке = 2.
        """
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        # Создаем дополнительных пользователей
        user2 = User.objects.create_user(username="user2", email="user2@test.com")
        user3 = User.objects.create_user(username="user3", email="user3@test.com")
        users = [user, user2, user3]
        
        # Создаем товар с остатком = 2
        product = Product.objects.create(
            name="Scarce Product",
            category=category,
            brand=brand,
            price=200.00,
            stock=2,  # Остаток меньше количества запросов
            is_active=True
        )
        
        results = []
        
        def add_item_for_user(user_obj):
            """Добавить товар для конкретного пользователя."""
            try:
                dto = AddItemInDTO(
                    cart_id=None,
                    product_id=product.id,
                    quantity=1,
                    user_id=user_obj.id,
                    session_key=None
                )
                
                time.sleep(0.005)  # Небольшая задержка
                
                cart = add_item_to_cart.handle(dto)
                return {"status": "success", "user_id": user_obj.id, "cart": cart}
                
            except InsufficientStockError:
                return {"status": "insufficient_stock", "user_id": user_obj.id}
            except Exception as e:
                return {"status": "error", "user_id": user_obj.id, "error": str(e)}
        
        # Запускаем три потока одновременно
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(add_item_for_user, user_obj) for user_obj in users]
            
            for future in as_completed(futures):
                results.append(future.result())
        
        # Анализируем результаты
        success_results = [r for r in results if r["status"] == "success"]
        insufficient_stock_results = [r for r in results if r["status"] == "insufficient_stock"]
        
        # Должно быть ровно 2 успешных и 1 неуспешный
        assert len(success_results) == 2, f"Ожидалось 2 успешных, получено {len(success_results)}"
        assert len(insufficient_stock_results) == 1, f"Ожидалась 1 ошибка остатков, получено {len(insufficient_stock_results)}"
        
        # Проверяем что остаток стал 0
        product.refresh_from_db()
        assert product.stock == 0, "Остаток должен стать 0"
        
        # Проверяем что у разных пользователей успешные покупки
        successful_user_ids = {r["user_id"] for r in success_results}
        assert len(successful_user_ids) == 2, "Товар должны получить 2 разных пользователя"
        
    @pytest.mark.slow
    def test_high_concurrency_stress_test(self, user, category, brand):
        """
        Стресс-тест: множество одновременных запросов на добавление товара.
        
        Этот тест помечен как @pytest.mark.slow, поскольку он требует времени.
        """
        # Создаем товар с ограниченным остатком
        product = Product.objects.create(
            name="Stress Test Product",
            category=category,
            brand=brand,  
            price=75.00,
            stock=5,  # Остаток меньше количества потоков
            is_active=True
        )
        
        num_threads = 10
        results = []
        
        def stress_worker(thread_id):
            """Рабочая функция для стресс-теста."""
            try:
                dto = AddItemInDTO(
                    cart_id=None,
                    product_id=product.id,
                    quantity=1,
                    user_id=user.id,
                    session_key=f"session_{thread_id}"
                )
                
                cart = add_item_to_cart.handle(dto)
                return {"status": "success", "thread_id": thread_id}
                
            except InsufficientStockError:
                return {"status": "insufficient_stock", "thread_id": thread_id}
            except Exception as e:
                return {"status": "error", "thread_id": thread_id, "error": str(e)}
        
        # Запускаем много потоков одновременно
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(stress_worker, i) for i in range(num_threads)]
            
            for future in as_completed(futures):
                results.append(future.result())
        
        # Анализируем результаты
        success_count = len([r for r in results if r["status"] == "success"])
        insufficient_stock_count = len([r for r in results if r["status"] == "insufficient_stock"])
        error_count = len([r for r in results if r["status"] == "error"])
        
        # Проверяем что система не сломалась
        assert len(results) == num_threads, "Все потоки должны вернуть результат"
        assert error_count == 0, f"Не должно быть неожиданных ошибок, получено {error_count}"
        
        # Успешных операций должно быть ровно равно первоначальному остатку
        assert success_count == 5, f"Успешных операций должно быть 5, получено {success_count}"
        assert insufficient_stock_count == 5, f"Отказов должно быть 5, получено {insufficient_stock_count}"
        
        # Проверяем финальное состояние товара
        product.refresh_from_db()
        assert product.stock == 0, "Остаток должен быть полностью исчерпан"
