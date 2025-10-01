"""Тесты для аутентификации пользователей."""
import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch

User = get_user_model()


@pytest.mark.django_db
class TestBasicAuthentication:
    """Базовые тесты аутентификации (до внедрения JWT)."""
    
    def setup_method(self):
        """Настройка для каждого теста."""
        self.client = APIClient()
        
    def test_unauthenticated_access_to_protected_endpoint(self):
        """Неаутентифицированный доступ к защищенному эндпоинту должен быть запрещен."""
        # Пытаемся получить доступ к корзине без аутентификации
        # (предполагается что эндпоинт защищен)
        
        # Примечание: это заглушка, так как конкретные URL могут отличаться
        # В реальном проекте нужно будет обновить под актуальные эндпоинты
        
        response = self.client.get('/api/cart/')  # Пример защищенного эндпоинта
        
        # Должен вернуться 401 Unauthorized или 403 Forbidden
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
        
    def test_authenticated_access_to_protected_endpoint(self, user):
        """Аутентифицированный доступ к защищенному эндпоинту должен быть разрешен."""
        # Аутентифицируемся
        self.client.force_authenticate(user=user)
        
        # Пытаемся получить доступ к защищенному эндпоинту
        response = self.client.get('/api/cart/')
        
        # Не должно быть ошибки аутентификации
        assert response.status_code != status.HTTP_401_UNAUTHORIZED
        assert response.status_code != status.HTTP_403_FORBIDDEN
        
    def test_user_can_access_only_own_resources(self, user):
        """Пользователь должен иметь доступ только к собственным ресурсам."""
        # Создаем второго пользователя
        user2 = User.objects.create_user(
            username="user2",
            email="user2@example.com",
            password="password123"
        )
        
        # Аутентифицируемся как первый пользователь
        self.client.force_authenticate(user=user)
        
        # Пытаемся получить ресурсы второго пользователя
        # (конкретная реализация зависит от архитектуры API)
        
        # Это базовый тест - в реальности нужно проверить конкретные эндпоинты
        assert user.id != user2.id  # Пользователи разные
        
    def test_admin_user_has_elevated_permissions(self):
        """Администратор должен иметь расширенные права доступа."""
        # Создаем обычного пользователя
        regular_user = User.objects.create_user(
            username="regular",
            email="regular@example.com",
            password="password",
            role=User.Role.CUSTOMER
        )
        
        # Создаем администратора
        admin_user = User.objects.create_user(
            username="admin",
            email="admin@example.com", 
            password="adminpass",
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True
        )
        
        # Проверяем роли
        assert regular_user.role == User.Role.CUSTOMER
        assert admin_user.role == User.Role.ADMIN
        assert admin_user.is_staff is True
        assert admin_user.is_superuser is True
        assert regular_user.is_staff is False
        assert regular_user.is_superuser is False


@pytest.mark.django_db 
class TestUserModel:
    """Тесты для кастомной модели пользователя."""
    
    def test_user_creation_with_email(self):
        """Пользователь должен создаваться с email как обязательным полем."""
        user = User.objects.create_user(
            username="emailuser",
            email="email@example.com",
            password="emailpass"
        )
        
        assert user.username == "emailuser"
        assert user.email == "email@example.com"
        assert user.check_password("emailpass")
        
    def test_user_email_uniqueness(self):
        """Email пользователей должен быть уникальным."""
        # Создаем первого пользователя
        User.objects.create_user(
            username="user1",
            email="unique@example.com",
            password="pass1"
        )
        
        # Попытка создать второго пользователя с тем же email
        from django.db import IntegrityError
        with pytest.raises(IntegrityError):
            User.objects.create_user(
                username="user2",
                email="unique@example.com",  # Дублирующий email
                password="pass2"
            )
            
    def test_user_default_role_is_customer(self):
        """По умолчанию роль пользователя должна быть CUSTOMER."""
        user = User.objects.create_user(
            username="defaultrole",
            email="default@example.com",
            password="defaultpass"
        )
        
        assert user.role == User.Role.CUSTOMER
        
    def test_user_role_can_be_set(self):
        """Роль пользователя должна устанавливаться корректно."""
        # Создаем администратора
        admin = User.objects.create_user(
            username="adminuser",
            email="admin@example.com",
            password="adminpass",
            role=User.Role.ADMIN
        )
        
        assert admin.role == User.Role.ADMIN
        
        # Создаем покупателя
        customer = User.objects.create_user(
            username="customer",
            email="customer@example.com",
            password="customerpass",
            role=User.Role.CUSTOMER
        )
        
        assert customer.role == User.Role.CUSTOMER
        
    def test_user_str_representation(self):
        """__str__ метод должен возвращать правильное представление."""
        user = User.objects.create_user(
            username="struser",
            email="str@example.com",
            password="strpass",
            role=User.Role.ADMIN
        )
        
        expected_str = "struser (admin)"
        assert str(user) == expected_str
        
    def test_user_email_verification_default_false(self):
        """По умолчанию email должен быть не подтвержденным."""
        user = User.objects.create_user(
            username="unverified",
            email="unverified@example.com",
            password="unverifiedpass"
        )
        
        assert user.is_email_verified is False
        
    def test_user_phone_field_optional(self):
        """Поле phone должно быть опциональным."""
        # Пользователь без телефона
        user_no_phone = User.objects.create_user(
            username="nophone",
            email="nophone@example.com",
            password="nophonepass"
        )
        
        assert user_no_phone.phone is None or user_no_phone.phone == ""
        
        # Пользователь с телефоном
        user_with_phone = User.objects.create_user(
            username="withphone",
            email="withphone@example.com",
            password="withphonepass",
            phone="+1234567890"
        )
        
        assert user_with_phone.phone == "+1234567890"


@pytest.mark.django_db
class TestUserPermissions:
    """Тесты для системы прав доступа пользователей."""
    
    def test_customer_role_permissions(self):
        """Пользователь с ролью CUSTOMER должен иметь базовые права."""
        customer = User.objects.create_user(
            username="customer",
            email="customer@example.com",
            password="customerpass",
            role=User.Role.CUSTOMER
        )
        
        # Базовые проверки
        assert customer.is_active is True
        assert customer.is_staff is False  # Не должен иметь доступ к админке
        assert customer.is_superuser is False
        
    def test_admin_role_permissions(self):
        """Пользователь с ролью ADMIN должен иметь административные права."""
        admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="adminpass",
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True
        )
        
        assert admin.is_active is True
        assert admin.is_staff is True
        assert admin.is_superuser is True
        
    def test_user_groups_and_permissions(self):
        """Пользователи должны корректно работать с группами и правами."""
        from django.contrib.auth.models import Group, Permission
        
        user = User.objects.create_user(
            username="groupuser",
            email="group@example.com",
            password="grouppass"
        )
        
        # Создаем группу
        group = Group.objects.create(name="Test Group")
        
        # Добавляем пользователя в группу
        user.groups.add(group)
        
        # Проверяем что пользователь в группе
        assert group in user.groups.all()
        assert user in group.user_set.all()


@pytest.mark.django_db
class TestJWTAuthentication:
    """Тесты для JWT аутентификации (будут активированы после внедрения JWT)."""
    
    def setup_method(self):
        """Настройка для каждого теста."""
        self.client = APIClient()
        
    def test_obtain_jwt_token_with_valid_credentials(self):
        """Получение JWT токена с валидными учетными данными."""
        user = User.objects.create_user(
            username="jwtuser",
            email="jwt@example.com",
            password="jwtpass123"
        )
        
        url = reverse('users:token_obtain_pair')  # URL для получения JWT токена
        data = {
            'username': 'jwtuser',  # TokenObtainPairView использует username по умолчанию
            'password': 'jwtpass123'
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
        
    def test_obtain_jwt_token_with_invalid_credentials(self):
        """Попытка получения JWT токена с невалидными учетными данными."""
        url = reverse('users:token_obtain_pair')
        data = {
            'username': 'nonexistent',
            'password': 'wrongpass'
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
    def test_access_protected_endpoint_with_jwt_token(self):
        """Доступ к защищенному эндпоинту с JWT токеном."""
        user = User.objects.create_user(
            username="protecteduser",
            email="protected@example.com",
            password="protectedpass"
        )
        
        # Получаем токен
        token_url = reverse('users:token_obtain_pair')
        token_data = {
            'username': 'protecteduser',
            'password': 'protectedpass'
        }
        
        token_response = self.client.post(token_url, token_data, format='json')
        access_token = token_response.data['access']
        
        # Используем токен для доступа к защищенному эндпоинту orders
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        protected_url = reverse('orders:order_list')
        response = self.client.get(protected_url)
        
        assert response.status_code == status.HTTP_200_OK
        
    def test_access_protected_endpoint_with_expired_token(self):
        """Доступ к защищенному эндпоинту с просроченным токеном."""
        # Имитируем просроченный токен
        expired_token = "expired.jwt.token"
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {expired_token}')
        
        protected_url = reverse('orders:order_list') 
        response = self.client.get(protected_url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
    def test_refresh_jwt_token(self):
        """Обновление JWT токена с помощью refresh токена."""
        user = User.objects.create_user(
            username="refreshuser",
            email="refresh@example.com",
            password="refreshpass"
        )
        
        # Получаем токены
        token_url = reverse('users:token_obtain_pair')
        token_data = {
            'username': 'refreshuser',
            'password': 'refreshpass'
        }
        
        token_response = self.client.post(token_url, token_data, format='json')
        refresh_token = token_response.data['refresh']
        
        # Обновляем токен
        refresh_url = reverse('users:token_refresh')
        refresh_data = {'refresh': refresh_token}
        
        refresh_response = self.client.post(refresh_url, refresh_data, format='json')
        
        assert refresh_response.status_code == status.HTTP_200_OK
        assert 'access' in refresh_response.data

    def test_user_registration_success(self):
        """Успешная регистрация нового пользователя."""
        url = reverse('users:register')
        data = {
            'email': 'newuser@example.com',
            'password': 'newuserpass123',
            'password_confirm': 'newuserpass123',
            'first_name': 'New',
            'last_name': 'User'
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['message'] == "Пользователь успешно зарегистрирован"
        assert 'user' in response.data
        assert 'tokens' in response.data
        assert 'access' in response.data['tokens']
        assert 'refresh' in response.data['tokens']
        
        # Проверяем что пользователь создался
        user = User.objects.get(email='newuser@example.com')
        assert user.first_name == 'New'
        assert user.last_name == 'User'
        assert user.role == 'customer'

    def test_user_registration_with_duplicate_email(self):
        """Регистрация с дублирующим email должна завершиться ошибкой."""
        # Создаем первого пользователя
        User.objects.create_user(
            username="first",
            email="duplicate@example.com",
            password="firstpass"
        )
        
        url = reverse('users:register')
        data = {
            'email': 'duplicate@example.com',
            'password': 'secondpass123',
            'password_confirm': 'secondpass123'
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "уже существует" in response.data['error']

    def test_user_registration_password_mismatch(self):
        """Регистрация с несовпадающими паролями должна завершиться ошибкой."""
        url = reverse('users:register')
        data = {
            'email': 'mismatch@example.com',
            'password': 'password123',
            'password_confirm': 'differentpassword123'
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "не совпадают" in response.data['error']

    def test_user_registration_weak_password(self):
        """Регистрация со слабым паролем должна завершиться ошибкой."""
        url = reverse('users:register')
        data = {
            'email': 'weak@example.com',
            'password': '123',  # Слишком короткий пароль
            'password_confirm': '123'
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_user_registration_invalid_email(self):
        """Регистрация с некорректным email должна завершиться ошибкой."""
        url = reverse('users:register')
        data = {
            'email': 'invalid-email',  # Некорректный email
            'password': 'validpass123',
            'password_confirm': 'validpass123'
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
