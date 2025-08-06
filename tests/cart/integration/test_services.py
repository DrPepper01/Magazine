import pytest
from unittest.mock import Mock, patch
from web_app.apps.cart.services import add_item_to_cart, update_item_qty, remove_item_from_cart, get_cart
from web_app.apps.cart.dtos import AddItemInDTO, UpdateItemInDTO, RemoveItemInDTO, GetCartInDTO
from web_app.apps.cart.exceptions import (
    ProductNotFoundError,
    ProductNotAvailableError,
    InsufficientStockError,
    MaxItemQuantityError
)

@pytest.fixture
def mock_repo():
    """Фикстура с моком репозитория"""
    repo = Mock()
    # Настраиваем базовые ответы для методов
    repo.get_or_create_cart.return_value = Mock(id=1, user_id=None, session_key="test")
    repo.get_cart.return_value = Mock(id=1)
    repo.list_items.return_value = []
    repo.cart_total.return_value = 0
    return repo

class TestAddItemToCart:
    """Тесты сервиса добавления товара в корзину"""
    
    def test_add_item_success(self, mock_repo):
        """Тест успешного добавления товара"""
        # Настраиваем мок
        mock_repo.check_product_availability.return_value = (True, "")
        mock_repo.add_item.return_value = Mock(id=1, product_id=1, quantity=2)
        
        # Вызываем сервис
        dto = AddItemInDTO(product_id=1, quantity=2)
        result = add_item_to_cart.handle(dto, mock_repo)
        
        # Проверяем результат
        assert result is not None
        mock_repo.check_product_availability.assert_called_once_with(1, 2)
        mock_repo.add_item.assert_called_once()

    @pytest.mark.parametrize("error_type,error_msg,expected_exception", [
        (
            "not found",
            "Product not found",
            ProductNotFoundError
        ),
        (
            "not available",
            "Product is not available",
            ProductNotAvailableError
        ),
        (
            "stock",
            "Only 1 items available",
            InsufficientStockError
        ),
    ])
    def test_add_item_errors(self, mock_repo, error_type, error_msg, expected_exception):
        """Параметризованный тест ошибок при добавлении товара"""
        # Настраиваем мок для возврата ошибки
        mock_repo.check_product_availability.return_value = (False, error_msg)
        
        # Проверяем, что вызывается правильное исключение
        with pytest.raises(expected_exception) as exc:
            dto = AddItemInDTO(product_id=1, quantity=2)
            add_item_to_cart.handle(dto, mock_repo)
        
        assert str(exc.value) == error_msg

    def test_add_item_max_quantity(self, mock_repo):
        """Тест превышения максимального количества товара"""
        with pytest.raises(MaxItemQuantityError):
            dto = AddItemInDTO(product_id=1, quantity=11)  # MAX_ITEM_QUANTITY = 10
            add_item_to_cart.handle(dto, mock_repo)

class TestUpdateItemQty:
    """Тесты сервиса обновления количества товара"""
    
    def test_update_quantity_success(self, mock_repo):
        """Тест успешного обновления количества"""
        # Настраиваем мок
        mock_repo.check_product_availability.return_value = (True, "")
        
        # Вызываем сервис
        dto = UpdateItemInDTO(cart_id=1, product_id=1, quantity=5)
        result = update_item_qty.handle(dto, mock_repo)
        
        # Проверяем результат
        assert result is not None
        mock_repo.check_product_availability.assert_called_once_with(1, 5)

    def test_update_quantity_not_available(self, mock_repo):
        """Тест обновления количества недоступного товара"""
        mock_repo.check_product_availability.return_value = (False, "Not available")
        
        with pytest.raises(ProductNotAvailableError):
            dto = UpdateItemInDTO(cart_id=1, product_id=1, quantity=5)
            update_item_qty.handle(dto, mock_repo)

class TestGetCart:
    """Тесты сервиса получения корзины"""
    
    def test_get_cart_by_id(self, mock_repo):
        """Тест получения корзины по ID"""
        dto = GetCartInDTO(cart_id=1, user_id=None, session_key=None)
        result = get_cart.handle(dto, mock_repo)
        
        assert result is not None
        mock_repo.get_cart.assert_called_once_with(1)

    def test_get_cart_create_new(self, mock_repo):
        """Тест создания новой корзины"""
        dto = GetCartInDTO(cart_id=None, user_id=1, session_key=None)
        result = get_cart.handle(dto, mock_repo)
        
        assert result is not None
        mock_repo.get_or_create_cart.assert_called_once_with(
            user_id=1,
            session_key=None
        )

class TestRemoveItemFromCart:
    """Тесты сервиса удаления товара из корзины"""
    
    def test_remove_item_success(self, mock_repo):
        """Тест успешного удаления товара"""
        dto = RemoveItemInDTO(cart_id=1, product_id=1)
        result = remove_item_from_cart.handle(dto, mock_repo)
        
        assert result is not None
        mock_repo.remove_item.assert_called_once_with(
            mock_repo.get_cart.return_value,
            1
        ) 