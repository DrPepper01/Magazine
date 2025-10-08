"""Unit-тесты для сервисов управления жизненным циклом корзины."""
import pytest
from datetime import timedelta
from django.utils import timezoneasd
from model_bakery import baker

from apps.cart.models import Cart, CartStatus
from apps.cart.services.cart_lifecycle import (
    mark_abandoned_carts,
    cleanup_old_carts,
    update_cart_expiration,
    get_cart_analytics
)


@pytest.mark.django_db
class TestMarkAbandonedCarts:
    """Тесты для функции mark_abandoned_carts."""
    
    def test_marks_expired_active_carts_as_abandoned(self, user):
        """Должна пометить активные корзины с истекшим expires_at как ABANDONED."""
        now = timezone.now()
        
        # Создаем активную корзину с истекшим временем
        expired_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ACTIVE,
            expires_at=now - timedelta(hours=1)
        )
        
        # Создаем активную корзину с валидным временем
        valid_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ACTIVE,
            expires_at=now + timedelta(days=30)
        )
        
        # Выполняем функцию
        updated_count = mark_abandoned_carts()
        
        # Проверяем результат
        assert updated_count == 1
        
        # Проверяем статусы корзин
        expired_cart.refresh_from_db()
        valid_cart.refresh_from_db()
        
        assert expired_cart.status == CartStatus.ABANDONED
        assert valid_cart.status == CartStatus.ACTIVE
    
    def test_ignores_already_abandoned_carts(self, user):
        """Не должна обрабатывать уже брошенные корзины."""
        now = timezone.now()
        
        # Создаем уже брошенную корзину с истекшим временем
        abandoned_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            expires_at=now - timedelta(hours=1)
        )
        
        # Выполняем функцию
        updated_count = mark_abandoned_carts()
        
        # Проверяем что ничего не изменилось
        assert updated_count == 0
        
        abandoned_cart.refresh_from_db()
        assert abandoned_cart.status == CartStatus.ABANDONED
        
    def test_ignores_converted_carts(self, user):
        """Не должна обрабатывать конвертированные корзины."""
        now = timezone.now()
        
        # Создаем конвертированную корзину с истекшим временем
        converted_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.CONVERTED,
            expires_at=now - timedelta(hours=1)
        )
        
        # Выполняем функцию
        updated_count = mark_abandoned_carts()
        
        # Проверяем что ничего не изменилось
        assert updated_count == 0
        
        converted_cart.refresh_from_db()
        assert converted_cart.status == CartStatus.CONVERTED
        
    def test_handles_multiple_expired_carts(self, user):
        """Должна обработать несколько истекших корзин одновременно."""
        now = timezone.now()
        
        # Создаем несколько истекших активных корзин
        expired_carts = baker.make(
            Cart,
            user=user,
            status=CartStatus.ACTIVE,
            expires_at=now - timedelta(hours=1),
            _quantity=3
        )
        
        # Выполняем функцию
        updated_count = mark_abandoned_carts()
        
        # Проверяем результат
        assert updated_count == 3
        
        # Проверяем что все корзины стали брошенными
        for cart in expired_carts:
            cart.refresh_from_db()
            assert cart.status == CartStatus.ABANDONED


@pytest.mark.django_db 
class TestCleanupOldCarts:
    """Тесты для функции cleanup_old_carts."""
    
    def test_deletes_old_abandoned_carts(self, user):
        """Должна удалить старые брошенные корзины."""
        now = timezone.now()
        old_date = now - timedelta(days=100)  # Старше 90 дней по умолчанию
        
        # Создаем старую брошенную корзину
        old_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            updated_at=old_date
        )
        
        # Создаем свежую брошенную корзину
        fresh_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            updated_at=now - timedelta(days=30)
        )
        
        # Выполняем функцию
        deleted_count = cleanup_old_carts(days_old=90)
        
        # Проверяем результат
        assert deleted_count == 1
        
        # Проверяем что старая корзина удалена, а свежая осталась
        assert not Cart.objects.filter(id=old_cart.id).exists()
        assert Cart.objects.filter(id=fresh_cart.id).exists()
        
    def test_ignores_active_carts(self, user):
        """Не должна удалять активные корзины, даже если они старые."""
        now = timezone.now()
        old_date = now - timedelta(days=100)
        
        # Создаем старую активную корзину
        old_active_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ACTIVE,
            updated_at=old_date
        )
        
        # Выполняем функцию
        deleted_count = cleanup_old_carts(days_old=90)
        
        # Проверяем что ничего не удалено
        assert deleted_count == 0
        assert Cart.objects.filter(id=old_active_cart.id).exists()
        
    def test_ignores_converted_carts(self, user):
        """Не должна удалять конвертированные корзины, даже если они старые."""
        now = timezone.now()
        old_date = now - timedelta(days=100)
        
        # Создаем старую конвертированную корзину
        old_converted_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.CONVERTED,
            updated_at=old_date
        )
        
        # Выполняем функцию
        deleted_count = cleanup_old_carts(days_old=90)
        
        # Проверяем что ничего не удалено
        assert deleted_count == 0
        assert Cart.objects.filter(id=old_converted_cart.id).exists()
        
    def test_respects_custom_days_old_parameter(self, user):
        """Должна учитывать пользовательский параметр days_old."""
        now = timezone.now()
        
        # Создаем корзину возрастом 50 дней
        cart_50_days = baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            updated_at=now - timedelta(days=50)
        )
        
        # Создаем корзину возрастом 20 дней
        cart_20_days = baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            updated_at=now - timedelta(days=20)
        )
        
        # Удаляем корзины старше 30 дней
        deleted_count = cleanup_old_carts(days_old=30)
        
        # Проверяем результат
        assert deleted_count == 1
        
        # Проверяем что удалена только старая корзина
        assert not Cart.objects.filter(id=cart_50_days.id).exists()
        assert Cart.objects.filter(id=cart_20_days.id).exists()


@pytest.mark.django_db
class TestUpdateCartExpiration:
    """Тесты для функции update_cart_expiration."""
    
    def test_updates_expires_at_field(self, user):
        """Должна обновить поле expires_at корзины."""
        # Создаем корзину
        cart = baker.make(Cart, user=user)
        original_expires_at = cart.expires_at
        
        # Обновляем время истечения
        update_cart_expiration(cart.id, days=15)
        
        # Проверяем что время изменилось
        cart.refresh_from_db()
        assert cart.expires_at != original_expires_at
        
        # Проверяем что новое время примерно соответствует ожидаемому
        expected_time = timezone.now() + timedelta(days=15)
        time_diff = abs((cart.expires_at - expected_time).total_seconds())
        assert time_diff < 60  # Разница меньше минуты
        
    def test_uses_default_30_days(self, user):
        """Должна использовать 30 дней по умолчанию."""
        cart = baker.make(Cart, user=user)
        
        # Обновляем время истечения без указания дней
        update_cart_expiration(cart.id)
        
        # Проверяем что установлено примерно 30 дней
        cart.refresh_from_db()
        expected_time = timezone.now() + timedelta(days=30)
        time_diff = abs((cart.expires_at - expected_time).total_seconds())
        assert time_diff < 60


@pytest.mark.django_db
class TestGetCartAnalytics:
    """Тесты для функции get_cart_analytics."""
    
    def test_returns_correct_analytics(self, user):
        """Должна возвращать корректную аналитику по корзинам."""
        # Создаем корзины с разными статусами
        baker.make(Cart, user=user, status=CartStatus.ACTIVE, _quantity=2)
        baker.make(Cart, user=user, status=CartStatus.ABANDONED, _quantity=1)
        baker.make(Cart, user=user, status=CartStatus.CONVERTED, _quantity=3)
        
        # Создаем анонимные корзины
        baker.make(Cart, user=None, session_key='anonymous1', status=CartStatus.ACTIVE)
        baker.make(Cart, user=None, session_key='anonymous2', status=CartStatus.ABANDONED)
        
        # Получаем аналитику
        analytics = get_cart_analytics()
        
        # Проверяем результат
        assert analytics['active_carts'] == 3  # 2 пользовательские + 1 анонимная
        assert analytics['abandoned_carts'] == 2  # 1 пользовательская + 1 анонимная
        assert analytics['converted_carts'] == 3  # Только пользовательские
        assert analytics['anonymous_carts'] == 2
        assert analytics['user_carts'] == 6  # 2 + 1 + 3
        
    def test_returns_zero_for_empty_database(self):
        """Должна возвращать нули для пустой базы данных."""
        analytics = get_cart_analytics()
        
        assert analytics['active_carts'] == 0
        assert analytics['abandoned_carts'] == 0
        assert analytics['converted_carts'] == 0
        assert analytics['anonymous_carts'] == 0
        assert analytics['user_carts'] == 0
