import pytest
from unittest.mock import Mock, MagicMock
from decimal import Decimal
import unittest.mock

from apps.catalog.services.category.create_category import (
    CreateCategoryService,
    CategoryAlreadyExistsError,
    ParentCategoryNotFoundError,
)
from apps.catalog.services.category.update_category import (
    UpdateCategoryService,
    CategoryNotFoundError,
    CircularReferenceError,
)
from apps.catalog.dtos.category_dtos import CategoryCreateInDTO, CategoryUpdateInDTO
from apps.catalog.domain.entities import Category, CategoryId


class TestCreateCategoryService:
    """Тесты для сервиса создания категорий"""

    def setup_method(self):
        """Настройка тестов"""
        self.repo_mock = Mock()
        self.service = CreateCategoryService(self.repo_mock)

    def test_create_category_success(self):
        """Тест успешного создания категории"""
        # Arrange
        dto = CategoryCreateInDTO(
            name="Test Category",
            slug="test-category",
            description="Test description"
        )
        
        # Мок репозитория
        self.repo_mock.is_name_unique.return_value = True
        self.repo_mock.is_slug_unique.return_value = True
        
        # Создаем реальный Category объект для возврата
        created_category = Category(
            id=CategoryId(1),
            name="Test Category",
            slug="test-category",
            description="Test description",
            parent_id=None,
            is_active=True,
            position=0,
            icon_url=None
        )
        self.repo_mock.create.return_value = created_category

        # Act
        result = self.service.execute(dto)

        # Assert
        assert result.name == "Test Category"
        assert result.slug == "test-category"
        self.repo_mock.is_name_unique.assert_called_once_with("Test Category")
        self.repo_mock.is_slug_unique.assert_called_once_with("test-category")
        self.repo_mock.create.assert_called_once()

    def test_create_category_duplicate_name(self):
        """Тест создания категории с дублирующимся именем"""
        # Arrange
        dto = CategoryCreateInDTO(name="Existing Category")
        self.repo_mock.is_name_unique.return_value = False

        # Act & Assert
        with pytest.raises(CategoryAlreadyExistsError):
            self.service.execute(dto)

    def test_create_category_with_parent(self):
        """Тест создания категории с родительской категорией"""
        # Arrange
        dto = CategoryCreateInDTO(
            name="Child Category",
            parent_id=1
        )
        
        parent_mock = Category(
            id=CategoryId(1),
            name="Parent Category",
            slug="parent",
            description="",
            parent_id=None,
            is_active=True,
            position=0,
            icon_url=None
        )
        
        self.repo_mock.is_name_unique.return_value = True
        self.repo_mock.is_slug_unique.return_value = True
        self.repo_mock.get_by_id.return_value = parent_mock
        
        created_category = Category(
            id=CategoryId(2),
            name="Child Category",
            slug="child-category",
            description="",
            parent_id=CategoryId(1),
            is_active=True,
            position=0,
            icon_url=None
        )
        self.repo_mock.create.return_value = created_category

        # Act
        result = self.service.execute(dto)

        # Assert
        # Проверяем что get_by_id вызывается только один раз при проверке родительской категории
        self.repo_mock.get_by_id.assert_called_once_with(CategoryId(1))
        assert result.name == "Child Category"
        assert result.parent_name == "Parent Category"  # Проверяем что имя родителя взято из сохраненного parent_mock

    def test_create_category_parent_not_found(self):
        """Тест создания категории с несуществующей родительской категорией"""
        # Arrange
        dto = CategoryCreateInDTO(
            name="Child Category",
            parent_id=999
        )
        
        self.repo_mock.is_name_unique.return_value = True
        self.repo_mock.is_slug_unique.return_value = True
        self.repo_mock.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ParentCategoryNotFoundError):
            self.service.execute(dto)


class TestUpdateCategoryService:
    """Тесты для сервиса обновления категорий"""

    def setup_method(self):
        """Настройка тестов"""
        self.repo_mock = Mock()
        self.service = UpdateCategoryService(self.repo_mock)

    def test_update_category_success(self):
        """Тест успешного обновления категории"""
        # Arrange
        category_id = 1
        dto = CategoryUpdateInDTO(
            name="Updated Category",
            description="Updated description"
        )
        
        existing_category = Category(
            id=CategoryId(1),
            name="Old Category",
            slug="old-category",
            description="Old description",
            parent_id=None,
            is_active=True,
            position=0,
            icon_url=None
        )
        
        updated_category = Category(
            id=CategoryId(1),
            name="Updated Category",
            slug="old-category",
            description="Updated description",
            parent_id=None,
            is_active=True,
            position=0,
            icon_url=None
        )
        
        self.repo_mock.get_by_id.return_value = existing_category
        self.repo_mock.is_name_unique.return_value = True
        self.repo_mock.update.return_value = updated_category

        # Act
        result = self.service.execute(category_id, dto)

        # Assert
        self.repo_mock.get_by_id.assert_called_once_with(CategoryId(1))
        self.repo_mock.update.assert_called_once()
        assert result.name == "Updated Category"

    def test_update_category_not_found(self):
        """Тест обновления несуществующей категории"""
        # Arrange
        category_id = 999
        dto = CategoryUpdateInDTO(name="Updated Category")
        
        self.repo_mock.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(CategoryNotFoundError):
            self.service.execute(category_id, dto)

    def test_update_category_simple_case(self):
        """Упрощенный тест обновления без циклических ссылок"""
        # Arrange
        category_id = 1
        dto = CategoryUpdateInDTO(
            name="Updated Category",
            description="New description"
        )
        
        existing_category = Category(
            id=CategoryId(1),
            name="Old Category",
            slug="old-category",
            description="Old description",
            parent_id=None,
            is_active=True,
            position=0,
            icon_url=None
        )
        
        updated_category = Category(
            id=CategoryId(1),
            name="Updated Category",
            slug="old-category",
            description="New description",
            parent_id=None,
            is_active=True,
            position=0,
            icon_url=None
        )
        
        self.repo_mock.get_by_id.return_value = existing_category
        self.repo_mock.is_name_unique.return_value = True
        self.repo_mock.update.return_value = updated_category

        # Act
        result = self.service.execute(category_id, dto)

        # Assert
        assert result.name == "Updated Category"
        assert result.description == "New description" 