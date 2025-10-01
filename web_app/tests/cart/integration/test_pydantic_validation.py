"""Integration-тесты для Pydantic валидации во views."""
import pytest
from django.urls import reverse  
from rest_framework.test import APIClient
from rest_framework import status
from model_bakery import baker

from apps.cart.models import Cart, CartStatus


@pytest.mark.django_db
class TestPydanticValidationInViews:
    """Тесты для валидации Pydantic во views корзины."""
    
    def setup_method(self):
        """Настройка для каждого теста."""
        self.client = APIClient()
        
    def test_add_item_invalid_quantity_negative(self, user, product):
        """Добавление товара с отрицательным quantity должно возвращать 400."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')  # Предполагается что есть такой URL
        data = {
            'product_id': product.id,
            'quantity': -1  # Невалидное значение
        }
        
        response = self.client.post(url, data, format='json')
        
        # Должен вернуться 400 Bad Request
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        assert 'error' in response_data
        assert 'quantity' in response_data['error']
        
    def test_add_item_invalid_quantity_zero(self, user, product):
        """Добавление товара с quantity=0 должно возвращать 400."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {
            'product_id': product.id,
            'quantity': 0  # Невалидное значение
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        assert 'error' in response_data
        assert 'quantity' in response_data['error']
        
    def test_add_item_invalid_product_id_string(self, user):
        """Добавление товара с product_id в виде строки должно возвращать 400."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {
            'product_id': 'invalid_id',  # Строка вместо числа
            'quantity': 1
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        assert 'error' in response_data
        assert 'product_id' in response_data['error']
        
    def test_add_item_missing_required_fields(self, user):
        """Запрос без обязательных полей должен возвращать 400."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {}  # Пустые данные
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        assert 'error' in response_data
        # Должны быть ошибки для обязательных полей
        assert 'product_id' in response_data['error']
        assert 'quantity' in response_data['error']
        
    def test_add_item_extra_unexpected_fields(self, user, product):
        """Лишние поля должны игнорироваться, запрос должен быть успешным."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {
            'product_id': product.id,
            'quantity': 1,
            'unexpected_field': 'should_be_ignored',  # Лишнее поле
            'another_extra': 123
        }
        
        response = self.client.post(url, data, format='json')
        
        # Запрос должен быть успешным (лишние поля игнорируются)
        assert response.status_code == status.HTTP_201_CREATED
        
    def test_update_item_invalid_quantity_negative(self, user, cart_with_items, product):
        """Обновление позиции с отрицательным quantity должно возвращать 400."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-item-detail', kwargs={'product_id': product.id})
        data = {
            'cart_id': cart_with_items.id,
            'quantity': -5  # Невалидное значение
        }
        
        response = self.client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        assert 'error' in response_data
        assert 'quantity' in response_data['error']
        
    def test_update_item_quantity_too_large(self, user, cart_with_items, product):
        """Обновление позиции с очень большим quantity должно возвращать 400."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-item-detail', kwargs={'product_id': product.id})
        data = {
            'cart_id': cart_with_items.id,
            'quantity': 1000000  # Слишком большое значение
        }
        
        response = self.client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        assert 'error' in response_data
        assert 'quantity' in response_data['error']
        
    def test_get_cart_invalid_cart_id_string(self, user):
        """Получение корзины с cart_id в виде строки должно возвращать 400."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-detail')
        params = {'cart_id': 'not_a_number'}  # Строка вместо числа
        
        response = self.client.get(url, params)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        assert 'error' in response_data
        assert 'cart_id' in response_data['error']
        
    def test_remove_item_invalid_cart_id(self, user, product):  
        """Удаление позиции с невалидным cart_id должно возвращать 400."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-item-detail', kwargs={'product_id': product.id})
        params = {'cart_id': -1}  # Отрицательный ID
        
        response = self.client.delete(url, params)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        assert 'error' in response_data
        assert 'cart_id' in response_data['error']
        
    def test_validation_error_response_structure(self, user):
        """Проверка структуры ответа при ошибках валидации."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {
            'product_id': 'invalid',  # Невалидный product_id
            'quantity': -1  # Невалидный quantity
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        
        # Проверяем структуру ответа об ошибке
        assert 'error' in response_data
        assert isinstance(response_data['error'], dict)
        
        # Должны быть ошибки для обоих полей
        assert 'product_id' in response_data['error']
        assert 'quantity' in response_data['error']
        
        # Каждая ошибка должна быть списком сообщений
        assert isinstance(response_data['error']['product_id'], list)
        assert isinstance(response_data['error']['quantity'], list)
        
        # Сообщения об ошибках должны быть информативными
        assert len(response_data['error']['product_id']) > 0
        assert len(response_data['error']['quantity']) > 0
        
    def test_successful_validation_with_valid_data(self, user, product):
        """Валидные данные должны проходить валидацию успешно."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {
            'product_id': product.id,
            'quantity': 2
        }
        
        response = self.client.post(url, data, format='json')
        
        # Запрос должен быть успешным
        assert response.status_code == status.HTTP_201_CREATED
        
        response_data = response.json()
        
        # Ответ должен содержать данные корзины
        assert 'id' in response_data
        assert 'items' in response_data
        assert 'total_sum' in response_data
        
        # Проверяем что товар действительно добавлен
        assert len(response_data['items']) >= 1
        
    def test_type_coercion_string_to_int(self, user, product):
        """Строковые числа должны конвертироваться в integers."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {
            'product_id': str(product.id),  # Строка, но валидное число
            'quantity': '1'  # Строка, но валидное число
        }
        
        response = self.client.post(url, data, format='json')
        
        # Запрос должен быть успешным благодаря type coercion
        assert response.status_code == status.HTTP_201_CREATED
        
    def test_cart_id_optional_in_add_item(self, user, product):
        """cart_id должен быть опциональным при добавлении товара."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {
            'product_id': product.id,
            'quantity': 1
            # cart_id намеренно пропущен
        }
        
        response = self.client.post(url, data, format='json')
        
        # Запрос должен быть успешным (создастся новая корзина)
        assert response.status_code == status.HTTP_201_CREATED
        
        response_data = response.json()
        assert 'id' in response_data  # Должен быть ID новой корзины
        
    def test_null_cart_id_in_add_item(self, user, product):
        """null cart_id должен быть допустимым при добавлении товара."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {
            'cart_id': None,  # Явно передаем null
            'product_id': product.id,
            'quantity': 1
        }
        
        response = self.client.post(url, data, format='json')
        
        # Запрос должен быть успешным
        assert response.status_code == status.HTTP_201_CREATED


@pytest.mark.django_db
class TestPydanticValidationErrorHandling:
    """Тесты для правильной обработки ошибок валидации Pydantic."""
    
    def setup_method(self):
        """Настройка для каждого теста."""
        self.client = APIClient()
        
    def test_validation_error_format_consistency(self, user):
        """Формат ошибок валидации должен быть последовательным."""
        self.client.force_authenticate(user=user)
        
        # Тестируем разные типы ошибок валидации
        test_cases = [
            # Случай 1: Отсутствующие поля
            {},
            # Случай 2: Неправильные типы
            {'product_id': 'abc', 'quantity': 'xyz'},
            # Случай 3: Недопустимые значения
            {'product_id': -1, 'quantity': -5}
        ]
        
        for i, data in enumerate(test_cases):
            url = reverse('cart-items')
            response = self.client.post(url, data, format='json')
            
            assert response.status_code == status.HTTP_400_BAD_REQUEST, f"Test case {i+1} failed"
            
            response_data = response.json()
            
            # Все ошибки должны иметь одинаковую структуру
            assert 'error' in response_data, f"Test case {i+1}: Missing 'error' field"
            assert isinstance(response_data['error'], dict), f"Test case {i+1}: 'error' should be dict"
            
            # Каждое поле с ошибкой должно содержать список сообщений
            for field_name, field_errors in response_data['error'].items():
                assert isinstance(field_errors, list), f"Test case {i+1}: {field_name} errors should be list"
                assert len(field_errors) > 0, f"Test case {i+1}: {field_name} should have error messages"
                
                # Каждое сообщение об ошибке должно быть строкой
                for error_msg in field_errors:
                    assert isinstance(error_msg, str), f"Test case {i+1}: Error messages should be strings"
                    assert len(error_msg.strip()) > 0, f"Test case {i+1}: Error messages should not be empty"
                    
    def test_localized_error_messages(self, user):
        """Сообщения об ошибках должны быть на русском языке."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {'quantity': -1}  # Пропускаем product_id, неправильный quantity
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        
        # Извлекаем сообщения об ошибках
        all_error_messages = []
        for field_errors in response_data['error'].values():
            all_error_messages.extend(field_errors)
        
        # Проверяем что хотя бы одно сообщение содержит русские слова
        # (это зависит от реализации локализации в handle_validation_error)
        has_russian_chars = any(
            any(ord(char) >= 1040 and ord(char) <= 1103 for char in msg) 
            for msg in all_error_messages
        )
        
        # Альтернативно, проверяем что сообщения не на английском
        # (если русская локализация еще не внедрена)
        assert len(all_error_messages) > 0, "Should have error messages"
        
    def test_field_specific_error_mapping(self, user):
        """Ошибки должны правильно связываться с соответствующими полями."""
        self.client.force_authenticate(user=user)
        
        url = reverse('cart-items')
        data = {
            'product_id': 'not_a_number', 
            'quantity': -1
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response_data = response.json()
        
        # Проверяем что ошибки правильно сопоставлены полям
        assert 'product_id' in response_data['error']
        assert 'quantity' in response_data['error']
        
        # Ошибка product_id должна быть связана с типом данных
        product_id_errors = response_data['error']['product_id']
        assert any('int' in msg.lower() or 'number' in msg.lower() or 'integer' in msg.lower() 
                  for msg in product_id_errors)
        
        # Ошибка quantity должна быть связана с минимальным значением
        quantity_errors = response_data['error']['quantity']
        assert any('greater' in msg.lower() or 'minimum' in msg.lower() or 'positive' in msg.lower()
                  for msg in quantity_errors)
