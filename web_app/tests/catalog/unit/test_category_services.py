"""Unit тесты для сервисов категорий catalog."""
import pytest
from decimal import Decimal
from unittest.mock import Mock

from apps.catalog.domain.entities import Category, CategoryId
from apps.catalog.dtos import (
    CategoryCreateInDTO, CategoryDetailOutDTO, CategoryUpdateInDTO
)
from apps.catalog.services.category.create_category import CreateCategoryService
from apps.catalog.services.category.update_category import UpdateCategoryService
from apps.catalog.services.category.deactivate_category import DeactivateCategoryService
from apps.catalog.services.category.get_category_tree import GetCategoryTreeService
from apps.catalog.services.category.move_category import MoveCategoryService
from apps.catalog.services.category.category_stats import CategoryStatsService


class TestCreateCategoryService:
    """Тесты для CreateCategoryService."""

    @pytest.fixture
    def category_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, category_repo_mock):
        return CreateCategoryService(category_repo_mock)

    def test_create_category_success(self, service, category_repo_mock):
        """Тест успешного создания категории."""
        # Arrange
        dto = CategoryCreateInDTO(
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        created_category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.is_slug_unique.return_value = True
        category_repo_mock.create.return_value = created_category

        # Act
        result = service.execute(dto)

        # Assert
        assert result.id == 1
        assert result.name == "Electronics"
        assert result.slug == "electronics"
        category_repo_mock.create.assert_called_once()

    def test_create_subcategory_success(self, service, category_repo_mock):
        """Тест успешного создания подкатегории."""
        # Arrange
        parent_category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        dto = CategoryCreateInDTO(
            name="Smartphones",
            slug="smartphones",
            description="Mobile phones",
            parent_id=1,
            is_active=True,
            position=1,
            icon_url=None
        )

        created_category = Category(
            id=CategoryId(2),
            name="Smartphones",
            slug="smartphones",
            description="Mobile phones",
            parent_id=CategoryId(1),
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.return_value = parent_category
        category_repo_mock.is_slug_unique.return_value = True
        category_repo_mock.create.return_value = created_category

        # Act
        result = service.execute(dto)

        # Assert
        assert result.parent_id == 1
        category_repo_mock.get_by_id.assert_called_once_with(CategoryId(1))

    def test_create_category_parent_not_found(self, service, category_repo_mock):
        """Тест создания категории с несуществующим родителем."""
        # Arrange
        dto = CategoryCreateInDTO(
            name="Smartphones",
            slug="smartphones",
            description="Mobile phones",
            parent_id=999,
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ValueError, match="Родительская категория с ID 999 не найдена"):
            service.execute(dto)

    def test_create_category_slug_not_unique(self, service, category_repo_mock):
        """Тест создания категории с неуникальным slug."""
        # Arrange
        dto = CategoryCreateInDTO(
            name="Electronics",
            slug="existing-slug",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.is_slug_unique.return_value = False

        # Act & Assert
        with pytest.raises(ValueError, match="Slug 'existing-slug' уже существует"):
            service.execute(dto)


class TestUpdateCategoryService:
    """Тесты для UpdateCategoryService."""

    @pytest.fixture
    def category_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, category_repo_mock):
        return UpdateCategoryService(category_repo_mock)

    def test_update_category_success(self, service, category_repo_mock):
        """Тест успешного обновления категории."""
        # Arrange
        dto = CategoryUpdateInDTO(
            category_id=1,
            name="Updated Electronics",
            slug="updated-electronics",
            description="Updated description",
            is_active=True,
            position=2,
            icon_url="new-icon.jpg"
        )

        existing_category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        updated_category = Category(
            id=CategoryId(1),
            name="Updated Electronics",
            slug="updated-electronics",
            description="Updated description",
            parent_id=None,
            is_active=True,
            position=2,
            icon_url="new-icon.jpg"
        )

        category_repo_mock.get_by_id.return_value = existing_category
        category_repo_mock.is_slug_unique_except.return_value = True
        category_repo_mock.update.return_value = updated_category

        # Act
        result = service.execute(dto)

        # Assert
        assert result.name == "Updated Electronics"
        assert result.slug == "updated-electronics"
        category_repo_mock.update.assert_called_once()

    def test_update_category_not_found(self, service, category_repo_mock):
        """Тест обновления несуществующей категории."""
        # Arrange
        dto = CategoryUpdateInDTO(
            category_id=999,
            name="Updated Electronics",
            slug="updated-electronics",
            description="Updated description"
        )

        category_repo_mock.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ValueError, match="Категория с ID 999 не найдена"):
            service.execute(dto)


class TestDeactivateCategoryService:
    """Тесты для DeactivateCategoryService."""

    @pytest.fixture
    def category_repo_mock(self):
        return Mock()

    @pytest.fixture
    def product_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, category_repo_mock, product_repo_mock):
        return DeactivateCategoryService(category_repo_mock, product_repo_mock)

    def test_deactivate_category_success(self, service, category_repo_mock, product_repo_mock):
        """Тест успешной деактивации категории."""
        # Arrange
        category_id = 1

        existing_category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        deactivated_category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=False,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.return_value = existing_category
        category_repo_mock.get_children.return_value = []
        product_repo_mock.count_by_category.return_value = 0
        category_repo_mock.update.return_value = deactivated_category

        # Act
        result = service.execute(category_id)

        # Assert
        assert result.is_active is False
        category_repo_mock.update.assert_called_once()

    def test_deactivate_category_with_children(self, service, category_repo_mock):
        """Тест деактивации категории с дочерними категориями."""
        # Arrange
        category_id = 1

        existing_category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        child_category = Category(
            id=CategoryId(2),
            name="Smartphones",
            slug="smartphones",
            description="Mobile phones",
            parent_id=CategoryId(1),
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.return_value = existing_category
        category_repo_mock.get_children.return_value = [child_category]

        # Act & Assert
        with pytest.raises(ValueError, match="Нельзя деактивировать категорию с активными подкатегориями"):
            service.execute(category_id)

    def test_deactivate_category_with_products(self, service, category_repo_mock, product_repo_mock):
        """Тест деактивации категории с товарами."""
        # Arrange
        category_id = 1

        existing_category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.return_value = existing_category
        category_repo_mock.get_children.return_value = []
        product_repo_mock.count_by_category.return_value = 5

        # Act & Assert
        with pytest.raises(ValueError, match="Нельзя деактивировать категорию с товарами"):
            service.execute(category_id)


class TestGetCategoryTreeService:
    """Тесты для GetCategoryTreeService."""

    @pytest.fixture
    def category_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, category_repo_mock):
        return GetCategoryTreeService(category_repo_mock)

    def test_get_category_tree_success(self, service, category_repo_mock):
        """Тест получения дерева категорий."""
        # Arrange
        categories = [
            Category(
                id=CategoryId(1),
                name="Electronics",
                slug="electronics",
                description="Electronic devices",
                parent_id=None,
                is_active=True,
                position=1,
                icon_url=None
            ),
            Category(
                id=CategoryId(2),
                name="Smartphones",
                slug="smartphones",
                description="Mobile phones",
                parent_id=CategoryId(1),
                is_active=True,
                position=1,
                icon_url=None
            )
        ]

        category_repo_mock.list_all.return_value = categories

        # Act
        result = service.execute()

        # Assert
        assert len(result.categories) == 1  # Только корневые категории
        assert result.categories[0].name == "Electronics"
        assert len(result.categories[0].children) == 1
        assert result.categories[0].children[0].name == "Smartphones"


class TestMoveCategoryService:
    """Тесты для MoveCategoryService."""

    @pytest.fixture
    def category_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, category_repo_mock):
        return MoveCategoryService(category_repo_mock)

    def test_move_category_success(self, service, category_repo_mock):
        """Тест успешного перемещения категории."""
        # Arrange
        category_to_move = Category(
            id=CategoryId(2),
            name="Smartphones",
            slug="smartphones",
            description="Mobile phones",
            parent_id=CategoryId(1),
            is_active=True,
            position=1,
            icon_url=None
        )

        new_parent = Category(
            id=CategoryId(3),
            name="Accessories",
            slug="accessories",
            description="Phone accessories",
            parent_id=None,
            is_active=True,
            position=2,
            icon_url=None
        )

        moved_category = Category(
            id=CategoryId(2),
            name="Smartphones",
            slug="smartphones",
            description="Mobile phones",
            parent_id=CategoryId(3),
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.side_effect = [category_to_move, new_parent]
        category_repo_mock.update.return_value = moved_category

        # Act
        result = service.execute(category_id=2, new_parent_id=3)

        # Assert
        assert result.parent_id == 3
        category_repo_mock.update.assert_called_once()

    def test_move_category_to_itself(self, service, category_repo_mock):
        """Тест перемещения категории в саму себя."""
        # Arrange
        category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.return_value = category

        # Act & Assert
        with pytest.raises(ValueError, match="Нельзя переместить категорию в саму себя"):
            service.execute(category_id=1, new_parent_id=1)

    def test_move_category_to_descendant(self, service, category_repo_mock):
        """Тест перемещения категории в свой подкатегорию."""
        # Arrange
        parent_category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        child_category = Category(
            id=CategoryId(2),
            name="Smartphones",
            slug="smartphones",
            description="Mobile phones",
            parent_id=CategoryId(1),
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.side_effect = [parent_category, child_category]
        category_repo_mock.is_descendant.return_value = True

        # Act & Assert
        with pytest.raises(ValueError, match="Нельзя переместить категорию в свою подкатегорию"):
            service.execute(category_id=1, new_parent_id=2)


class TestCategoryStatsService:
    """Тесты для CategoryStatsService."""

    @pytest.fixture
    def category_repo_mock(self):
        return Mock()

    @pytest.fixture
    def product_repo_mock(self):
        return Mock()

    @pytest.fixture
    def service(self, category_repo_mock, product_repo_mock):
        return CategoryStatsService(category_repo_mock, product_repo_mock)

    def test_get_category_stats_success(self, service, category_repo_mock, product_repo_mock):
        """Тест получения статистики категории."""
        # Arrange
        category = Category(
            id=CategoryId(1),
            name="Electronics",
            slug="electronics",
            description="Electronic devices",
            parent_id=None,
            is_active=True,
            position=1,
            icon_url=None
        )

        category_repo_mock.get_by_id.return_value = category
        category_repo_mock.count_children.return_value = 3
        product_repo_mock.count_by_category.return_value = 15
        product_repo_mock.count_active_by_category.return_value = 12

        # Act
        result = service.execute(category_id=1)

        # Assert
        assert result.category_id == 1
        assert result.children_count == 3
        assert result.products_count == 15
        assert result.active_products_count == 12
        assert result.inactive_products_count == 3

    def test_get_category_stats_not_found(self, service, category_repo_mock):
        """Тест получения статистики несуществующей категории."""
        # Arrange
        category_repo_mock.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ValueError, match="Категория с ID 999 не найдена"):
            service.execute(category_id=999) 