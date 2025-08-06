import pytest
from django.db.models import Sum, F
from web_app.apps.cart.repos import DjangoCartRepository
from web_app.apps.cart.models import Cart, CartItem

pytestmark = pytest.mark.django_db

@pytest.fixture
def repo():
    return DjangoCartRepository()

def test_get_or_create_cart_for_user(repo, user):
    """Тест создания/получения корзины для пользователя"""
    # Первый вызов - создание
    cart1 = repo.get_or_create_cart(user_id=user.id, session_key=None)
    assert cart1.user == user
    assert Cart.objects.count() == 1

    # Второй вызов - получение
    cart2 = repo.get_or_create_cart(user_id=user.id, session_key=None)
    assert cart2 == cart1
    assert Cart.objects.count() == 1

def test_get_or_create_cart_for_anonymous(repo):
    """Тест создания/получения корзины для анонимного пользователя"""
    session_key = "test_session"
    cart = repo.get_or_create_cart(user_id=None, session_key=session_key)
    assert cart.session_key == session_key
    assert cart.user is None

def test_get_cart(repo, cart):
    """Тест получения корзины по ID"""
    found_cart = repo.get_cart(cart.id)
    assert found_cart == cart

def test_add_item_new(repo, cart, product):
    """Тест добавления нового товара в корзину"""
    item = repo.add_item(cart, product.id, quantity=2)
    assert item.cart == cart
    assert item.product == product
    assert item.quantity == 2

def test_add_item_existing(repo, cart, product):
    """Тест добавления существующего товара в корзину"""
    # Первое добавление
    item1 = repo.add_item(cart, product.id, quantity=2)
    assert item1.quantity == 2

    # Второе добавление
    item2 = repo.add_item(cart, product.id, quantity=3)
    assert item2.quantity == 5  # 2 + 3
    assert CartItem.objects.filter(cart=cart).count() == 1

def test_list_items(repo, cart, product):
    """Тест получения списка товаров в корзине"""
    # Добавляем товар
    repo.add_item(cart, product.id, quantity=2)
    
    # Получаем список
    items = repo.list_items(cart)
    assert len(items) == 1
    assert items[0].product == product
    assert items[0].quantity == 2

def test_remove_item(repo, cart, product):
    """Тест удаления товара из корзины"""
    # Добавляем товар
    repo.add_item(cart, product.id, quantity=2)
    assert CartItem.objects.filter(cart=cart).count() == 1

    # Удаляем товар
    repo.remove_item(cart, product.id)
    assert CartItem.objects.filter(cart=cart).count() == 0

def test_cart_total(repo, cart, product):
    """Тест подсчета общей стоимости корзины"""
    # Добавляем товар
    quantity = 2
    repo.add_item(cart, product.id, quantity=quantity)
    
    # Проверяем общую стоимость
    total = repo.cart_total(cart)
    expected_total = float(product.price * quantity)
    assert total == expected_total

@pytest.mark.parametrize("quantity,expected_available", [
    (1, True),      # доступное количество
    (1000, False),  # недостаточно на складе
])
def test_check_product_availability(repo, product, quantity, expected_available):
    """Параметризованный тест проверки доступности товара"""
    available, _ = repo.check_product_availability(product.id, quantity)
    assert available == expected_available

def test_check_product_availability_not_found(repo):
    """Тест проверки несуществующего товара"""
    available, reason = repo.check_product_availability(999999, 1)
    assert available is False
    assert "not found" in reason.lower()

def test_check_product_availability_inactive(repo, product):
    """Тест проверки неактивного товара"""
    # Деактивируем товар
    product.is_active = False
    product.save()
    
    available, reason = repo.check_product_availability(product.id, 1)
    assert available is False
    assert "not available" in reason.lower() 