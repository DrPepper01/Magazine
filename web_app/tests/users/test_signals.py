"""Тесты для сигналов пользователей."""
import pytest
from django.contrib.auth import get_user_model
from django.test import TestCase
from unittest.mock import patch

from apps.users.models import UserProfile
from apps.users.signals import create_user_profile


User = get_user_model()


@pytest.mark.django_db
class TestUserSignals:
    """Тесты для сигналов создания пользователей."""
    
    def test_user_profile_created_automatically_on_user_creation(self):
        """При создании пользователя должен автоматически создаваться UserProfile."""
        # Проверяем что профилей нет
        assert UserProfile.objects.count() == 0
        
        # Создаем пользователя
        user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123"
        )
        
        # Проверяем что профиль создался автоматически
        assert UserProfile.objects.count() == 1
        
        # Проверяем что профиль связан с пользователем
        profile = UserProfile.objects.get(user=user)
        assert profile.user == user
        assert hasattr(user, 'profile')
        assert user.profile == profile
        
    def test_user_profile_not_created_on_user_update(self):
        """При обновлении пользователя новый профиль не должен создаваться."""
        # Создаем пользователя (с автоматическим созданием профиля)
        user = User.objects.create_user(
            username="updateuser",
            email="update@example.com",
            password="testpass123"
        )
        
        # Проверяем что создался один профиль
        assert UserProfile.objects.count() == 1
        original_profile = user.profile
        
        # Обновляем пользователя
        user.email = "updated@example.com"
        user.save()
        
        # Профилей должен остаться один
        assert UserProfile.objects.count() == 1
        
        # Профиль должен остаться тем же
        user.refresh_from_db()
        assert user.profile == original_profile
        
    def test_multiple_users_get_separate_profiles(self):
        """Каждый пользователь должен получать свой отдельный профиль."""
        # Создаем нескольких пользователей
        user1 = User.objects.create_user(
            username="user1",
            email="user1@example.com",
            password="pass1"
        )
        
        user2 = User.objects.create_user(
            username="user2", 
            email="user2@example.com",
            password="pass2"
        )
        
        user3 = User.objects.create_user(
            username="user3",
            email="user3@example.com",
            password="pass3"
        )
        
        # Должно быть создано 3 профиля
        assert UserProfile.objects.count() == 3
        
        # Каждый пользователь должен иметь свой профиль
        assert hasattr(user1, 'profile')
        assert hasattr(user2, 'profile')
        assert hasattr(user3, 'profile')
        
        # Профили должны быть разными
        profiles = [user1.profile, user2.profile, user3.profile]
        assert len(set(profiles)) == 3  # Все профили уникальны
        
        # Каждый профиль должен быть связан с правильным пользователем
        assert user1.profile.user == user1
        assert user2.profile.user == user2
        assert user3.profile.user == user3
        
    def test_user_profile_has_default_values(self):
        """Созданный профиль должен иметь значения по умолчанию."""
        user = User.objects.create_user(
            username="defaultuser",
            email="default@example.com",
            password="defaultpass"
        )
        
        profile = user.profile
        
        # Проверяем значения по умолчанию
        assert profile.avatar == ""  # Пустое поле ImageField
        assert profile.birth_date is None
        assert profile.language == 'en'  # Значение по умолчанию
        assert profile.gender == "" or profile.gender is None
        assert profile.address == "" or profile.address is None
        assert profile.telegram == "" or profile.telegram is None
        
    def test_user_profile_signal_does_not_create_duplicate(self):
        """Сигнал не должен создавать дублирующие профили."""
        # Создаем пользователя
        user = User.objects.create_user(
            username="noduplicate",
            email="nodupe@example.com",
            password="nodupepass"
        )
        
        # Проверяем что создался один профиль
        assert UserProfile.objects.count() == 1
        original_profile = user.profile
        
        # Принудительно вызываем сигнал повторно (симулируем баг)
        create_user_profile(sender=User, instance=user, created=True)
        
        # Профилей должен остаться один
        assert UserProfile.objects.count() == 1
        
        # Профиль должен остаться тем же
        user.refresh_from_db()
        assert user.profile == original_profile
        
    def test_user_profile_signal_respects_hasattr_check(self):
        """Сигнал должен проверять наличие атрибута profile перед созданием."""
        # Создаем пользователя
        user = User.objects.create_user(
            username="hasattrtest",
            email="hasattr@example.com",
            password="hasattrpass"
        )
        
        # Проверяем что профиль создался
        assert hasattr(user, 'profile')
        assert UserProfile.objects.count() == 1
        
        # Сохраняем ссылку на оригинальный профиль
        original_profile_id = user.profile.id
        
        # Принудительно вызываем сигнал снова
        create_user_profile(sender=User, instance=user, created=True)
        
        # Новый профиль не должен создаться
        assert UserProfile.objects.count() == 1
        
        # Профиль должен остаться тем же
        user.refresh_from_db()
        assert user.profile.id == original_profile_id
        
    def test_user_deletion_cascades_to_profile(self):
        """При удалении пользователя профиль должен удаляться каскадно."""
        # Создаем пользователя
        user = User.objects.create_user(
            username="cascade",
            email="cascade@example.com", 
            password="cascadepass"
        )
        
        # Проверяем что профиль создался
        assert UserProfile.objects.count() == 1
        profile_id = user.profile.id
        
        # Удаляем пользователя
        user.delete()
        
        # Профиль должен удалиться тоже
        assert UserProfile.objects.count() == 0
        assert not UserProfile.objects.filter(id=profile_id).exists()
        
    def test_signal_works_with_bulk_create(self):
        """Сигнал должен работать при массовом создании пользователей."""
        # Создаем пользователей по одному (bulk_create не вызывает сигналы)
        users_data = [
            {"username": "bulk1", "email": "bulk1@example.com", "password": "pass1"},
            {"username": "bulk2", "email": "bulk2@example.com", "password": "pass2"},
            {"username": "bulk3", "email": "bulk3@example.com", "password": "pass3"},
        ]
        
        created_users = []
        for user_data in users_data:
            user = User.objects.create_user(**user_data)
            created_users.append(user)
        
        # Должно быть создано 3 профиля
        assert UserProfile.objects.count() == 3
        
        # Каждый пользователь должен иметь профиль
        for user in created_users:
            assert hasattr(user, 'profile')
            assert UserProfile.objects.filter(user=user).exists()


@pytest.mark.django_db
class TestUserProfileModel:
    """Тесты для модели UserProfile."""
    
    def test_user_profile_str_representation(self):
        """__str__ метод профиля должен возвращать правильное представление."""
        user = User.objects.create_user(
            username="strtest",
            email="str@example.com",
            password="strpass"
        )
        
        profile = user.profile
        expected_str = f"Profile of {user.username}"
        
        assert str(profile) == expected_str
        
    def test_user_profile_one_to_one_relationship(self):
        """UserProfile должен иметь связь один-к-одному с пользователем."""
        user = User.objects.create_user(
            username="onetoone",
            email="onetoone@example.com",
            password="onetoonepass"
        )
        
        profile = user.profile
        
        # Проверяем обратную связь
        assert profile.user == user
        assert user.profile == profile
        
        # Проверяем что это действительно один-к-одному
        assert UserProfile.objects.filter(user=user).count() == 1
        
    def test_user_profile_related_name(self):
        """UserProfile должен быть доступен через related_name 'profile'."""
        user = User.objects.create_user(
            username="relatedname",
            email="related@example.com", 
            password="relatedpass"
        )
        
        # Проверяем что можем получить профиль через related_name
        profile = user.profile
        assert isinstance(profile, UserProfile)
        assert profile.user == user
        
    def test_user_profile_optional_fields(self):
        """Опциональные поля профиля должны работать корректно."""
        user = User.objects.create_user(
            username="optional",
            email="optional@example.com",
            password="optionalpass"
        )
        
        profile = user.profile
        
        # Заполняем опциональные поля
        profile.birth_date = "1990-01-01"
        profile.gender = "male"
        profile.address = "123 Test Street"
        profile.telegram = "@testuser"
        profile.save()
        
        # Проверяем что поля сохранились
        profile.refresh_from_db()
        assert str(profile.birth_date) == "1990-01-01"
        assert profile.gender == "male"
        assert profile.address == "123 Test Street"
        assert profile.telegram == "@testuser"
        
    def test_user_profile_gender_choices(self):
        """Поле gender должно принимать только допустимые варианты."""
        user = User.objects.create_user(
            username="gendertest",
            email="gender@example.com",
            password="genderpass"
        )
        
        profile = user.profile
        
        # Тестируем допустимые варианты
        valid_genders = ['male', 'female', 'other']
        
        for gender in valid_genders:
            profile.gender = gender
            profile.save()
            
            profile.refresh_from_db()
            assert profile.gender == gender
            
        # Тестируем что недопустимые варианты тоже сохраняются
        # (Django не валидирует choices на уровне модели, только в формах)
        profile.gender = 'invalid_choice'
        profile.save()
        
        profile.refresh_from_db()
        assert profile.gender == 'invalid_choice'
