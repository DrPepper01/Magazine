import pytest
from unittest.mock import Mock
from apps.cart.services.add_item_to_cart import handle as add_item_to_cart
from apps.cart.services.update_item_qty import handle as update_item_qty
from apps.cart.services.remove_item_from_cart import handle as remove_item_from_cart
from apps.cart.services.get_cart import handle as get_cart
from apps.cart.dtos.cart_in_dtos import AddItemInDTO, UpdateItemInDTO, RemoveItemInDTO, GetCartInDTO
from apps.cart.exceptions import (
    ProductNotFoundError,
    ProductNotAvailableError,
    InsufficientStockError,
    MaxItemQuantityError,
)
from apps.catalog.interfaces.product_repository import IProductRepository

@pytest.fixture
def mock_repo():
    """Фикстура с моком репозитория корзины."""
    repo = Mock()
    repo.get_or_create_cart.return_value = Mock(id=1, user_id=None, session_key="test")
    repo.get_cart.return_value = Mock(id=1)
    repo.fetch_items_snapshot.return_value = []  # Возвращаем пустой список
    repo.cart_total.return_value = 0
    return repo

@pytest.fixture
def mock_product_repo():
    """Фикстура с моком репозитория продуктов."""
    repo = Mock(spec=IProductRepository)
    repo.get_by_id.return_value = Mock(id=1, stock=10, is_active=True)
    return repo


class TestAddItemToCart:
    """Тесты сервиса добавления товара в корзину."""
    
    def test_add_item_success(self, mock_repo, mock_product_repo):
        """Тест успешного добавления товара."""
        dto = AddItemInDTO(cart_id=1, product_id=1, quantity=2)
        add_item_to_cart(dto, mock_repo, mock_product_repo)
        mock_repo.add_item.assert_called_once()

    def test_add_item_product_not_found(self, mock_repo, mock_product_repo):
        """Тест добавления несуществующего товара."""
        mock_product_repo.get_by_id.return_value = None
        dto = AddItemInDTO(cart_id=1, product_id=999, quantity=1)
        with pytest.raises(ProductNotFoundError):
            add_item_to_cart(dto, mock_repo, mock_product_repo)

    def test_add_item_insufficient_stock(self, mock_repo, mock_product_repo):
        """Тест добавления товара с недостаточным остатком."""
        mock_product_repo.get_by_id.return_value.stock = 1
        dto = AddItemInDTO(cart_id=1, product_id=1, quantity=5)
        with pytest.raises(InsufficientStockError):
            add_item_to_cart(dto, mock_repo, mock_product_repo)
    
    def test_add_item_max_quantity(self, mock_repo, mock_product_repo):
        """Тест превышения максимального количества."""
        dto = AddItemInDTO(cart_id=1, product_id=1, quantity=101) # MAX_ITEM_QUANTITY = 100
        with pytest.raises(MaxItemQuantityError):
            add_item_to_cart(dto, mock_repo, mock_product_repo)

class TestUpdateItemQty:
    """Тесты сервиса обновления количества товара."""
    
    def test_update_quantity_success(self, mock_repo, mock_product_repo):
        """Тест успешного обновления количества."""
        dto = UpdateItemInDTO(cart_id=1, product_id=1, quantity=5)
        update_item_qty(dto, mock_repo, mock_product_repo)
        mock_repo.update_item_quantity.assert_called_once()

    def test_update_quantity_to_zero_removes_item(self, mock_repo, mock_product_repo):
        """Тест, что обновление до 0 удаляет товар."""
        dto = UpdateItemInDTO(cart_id=1, product_id=1, quantity=0)
        update_item_qty(dto, mock_repo, mock_product_repo)
        mock_repo.remove_item.assert_called_once()

class TestGetCart:
    """Тесты сервиса получения корзины."""
    
    def test_get_cart_by_id(self, mock_repo):
        """Тест получения корзины по ID."""
        dto = GetCartInDTO(cart_id=1)
        get_cart(dto, mock_repo)
        mock_repo.get_cart.assert_called_once_with(1)

    def test_get_cart_create_new(self, mock_repo):
        """Тест создания новой корзины."""
        dto = GetCartInDTO(user_id=1)
        get_cart(dto, mock_repo)
        mock_repo.get_or_create_cart.assert_called_once_with(user_id=1, session_key=None)

class TestRemoveItemFromCart:
    """Тесты сервиса удаления товара из корзины."""
    
    def test_remove_item_success(self, mock_repo):
        """Тест успешного удаления товара."""
        dto = RemoveItemInDTO(cart_id=1, product_id=1)
        remove_item_from_cart(dto, mock_repo)
        mock_repo.remove_item.assert_called_once() 