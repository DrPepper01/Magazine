import pytest
from decimal import Decimal
from apps.cart.repos import DjangoCartRepository
from apps.cart.models import Cart, CartItem

pytestmark = pytest.mark.django_db


@pytest.fixture
def repo():
    return DjangoCartRepository()


def test_get_or_create_cart_for_user(repo, user):
    """Тест создания/получения корзины для пользователя."""
    cart1 = repo.get_or_create_cart(user_id=user.id)
    assert cart1.user == user
    assert Cart.objects.count() == 1

    cart2 = repo.get_or_create_cart(user_id=user.id)
    assert cart2 == cart1
    assert Cart.objects.count() == 1


def test_get_or_create_cart_for_anonymous(repo):
    """Тест создания/получения корзины для анонимного пользователя."""
    session_key = "test_session"
    cart = repo.get_or_create_cart(session_key=session_key)
    assert cart.session_key == session_key
    assert cart.user is None


def test_get_cart(repo, cart):
    """Тест получения корзины по ID."""
    found_cart = repo.get_cart(cart.id)
    assert found_cart == cart


def test_add_item_new(repo, cart, product):
    """Тест добавления нового товара в корзину."""
    item = repo.add_item(cart, product.id, quantity=2)
    assert item.cart == cart
    assert item.product == product
    assert item.quantity == 2
    assert item.price_at_time == Decimal(str(product.price))


def test_add_item_existing(repo, cart, product):
    """Тест добавления существующего товара в корзину."""
    item1 = repo.add_item(cart, product.id, quantity=2)
    assert item1.quantity == 2

    item2 = repo.add_item(cart, product.id, quantity=3)
    item2.refresh_from_db()  # Обновляем объект из БД
    assert item2.quantity == 5
    assert CartItem.objects.count() == 1


def test_list_items(repo, cart, product):
    """Тест получения списка товаров в корзине."""
    repo.add_item(cart, product.id, quantity=2)
    items = repo.list_items(cart)
    assert len(items) == 1
    assert items[0].product == product
    assert items[0].quantity == 2


def test_remove_item(repo, cart, product):
    """Тест удаления товара из корзины."""
    repo.add_item(cart, product.id, quantity=2)
    assert CartItem.objects.count() == 1
    repo.remove_item(cart, product.id)
    assert CartItem.objects.count() == 0


def test_cart_total(repo, cart, product):
    """Тест подсчета общей стоимости корзины."""
    quantity = 2
    repo.add_item(cart, product.id, quantity=quantity)

    # Добавим еще один товар для проверки
    other_product = product.__class__.objects.create(
        name="Another Product",
        slug="another-product",
        sku="ANOTHER-SKU",
        price=Decimal("50.00"),
        stock=5,
        is_active=True,
        category=product.category
    )
    repo.add_item(cart, other_product.id, quantity=1)

    total = repo.cart_total(cart)
    expected_total = (Decimal(str(product.price)) * quantity) + other_product.price
    assert total == expected_total 