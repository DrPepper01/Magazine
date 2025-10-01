"""Integration-тесты для management команд корзины."""
import pytest
from datetime import timedelta
from django.utils import timezone
from django.core.management import call_command
from django.test import TestCase
from io import StringIO
from model_bakery import baker

from apps.cart.models import Cart, CartStatus


@pytest.mark.django_db
class TestCleanupCartsCommand:
    """Integration-тесты для команды cleanup_carts."""
    
    def test_command_executes_without_errors(self, user):
        """Команда должна выполняться без ошибок."""
        # Создаем тестовые данные
        baker.make(Cart, user=user, status=CartStatus.ACTIVE)
        baker.make(Cart, user=user, status=CartStatus.ABANDONED)
        
        # Захватываем вывод команды
        out = StringIO()
        
        # Выполняем команду
        call_command('cleanup_carts', stdout=out)
        
        # Проверяем что команда выполнилась успешно
        output = out.getvalue()
        assert 'Очистка завершена' in output
        assert 'Помечено как брошенные' in output
        assert 'Удалено старых корзин' in output
        
    def test_mark_abandoned_option(self, user):
        """Тест опции --mark-abandoned."""
        now = timezone.now()
        
        # Создаем истекшую активную корзину
        expired_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ACTIVE,
            expires_at=now - timedelta(hours=1)
        )
        
        # Создаем валидную активную корзину
        valid_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ACTIVE,
            expires_at=now + timedelta(days=30)
        )
        
        out = StringIO()
        
        # Выполняем команду с опцией --mark-abandoned
        call_command('cleanup_carts', '--mark-abandoned', stdout=out)
        
        # Проверяем результат
        output = out.getvalue()
        assert 'Помечено как брошенные: 1 корзин' in output
        
        # Проверяем изменения в БД
        expired_cart.refresh_from_db()
        valid_cart.refresh_from_db()
        
        assert expired_cart.status == CartStatus.ABANDONED
        assert valid_cart.status == CartStatus.ACTIVE
        
    def test_delete_old_option(self, user):
        """Тест опции --delete-old."""
        now = timezone.now()
        old_date = now - timedelta(days=100)
        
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
        
        out = StringIO()
        
        # Выполняем команду с опцией --delete-old
        call_command('cleanup_carts', '--delete-old', '--days-old=90', stdout=out)
        
        # Проверяем результат
        output = out.getvalue()
        assert 'Удалено старых корзин: 1' in output
        
        # Проверяем изменения в БД
        assert not Cart.objects.filter(id=old_cart.id).exists()
        assert Cart.objects.filter(id=fresh_cart.id).exists()
        
    def test_custom_days_old_parameter(self, user):
        """Тест пользовательского параметра --days-old."""
        now = timezone.now()
        
        # Создаем корзины разного возраста
        cart_50_days = baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            updated_at=now - timedelta(days=50)
        )
        
        cart_20_days = baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            updated_at=now - timedelta(days=20)
        )
        
        out = StringIO()
        
        # Удаляем корзины старше 30 дней
        call_command('cleanup_carts', '--delete-old', '--days-old=30', stdout=out)
        
        # Проверяем результат
        output = out.getvalue()
        assert 'Удалено старых корзин: 1' in output
        
        # Проверяем что удалена только старая корзина
        assert not Cart.objects.filter(id=cart_50_days.id).exists()
        assert Cart.objects.filter(id=cart_20_days.id).exists()
        
    def test_analytics_option(self, user):
        """Тест опции --analytics."""
        # Создаем корзины разных типов для аналитики
        baker.make(Cart, user=user, status=CartStatus.ACTIVE, _quantity=2)
        baker.make(Cart, user=user, status=CartStatus.ABANDONED, _quantity=1)  
        baker.make(Cart, user=user, status=CartStatus.CONVERTED, _quantity=3)
        baker.make(Cart, user=None, session_key='anon1', status=CartStatus.ACTIVE)
        
        out = StringIO()
        
        # Выполняем команду с опцией --analytics
        call_command('cleanup_carts', '--analytics', stdout=out)
        
        # Проверяем результат
        output = out.getvalue()
        assert '=== Аналитика корзин ===' in output
        assert 'Активные корзины: 3' in output
        assert 'Брошенные корзины: 1' in output
        assert 'Конвертированные корзины: 3' in output
        assert 'Анонимные корзины: 1' in output
        assert 'Пользовательские корзины: 6' in output
        
    def test_dry_run_option(self, user):
        """Тест опции --dry-run."""
        now = timezone.now()
        
        # Создаем истекшую активную корзину
        baker.make(
            Cart,
            user=user,
            status=CartStatus.ACTIVE,
            expires_at=now - timedelta(hours=1)
        )
        
        # Создаем старую брошенную корзину
        old_date = now - timedelta(days=100)
        baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            updated_at=old_date
        )
        
        out = StringIO()
        
        # Выполняем команду в dry-run режиме
        call_command(
            'cleanup_carts', 
            '--dry-run', 
            '--mark-abandoned', 
            '--delete-old', 
            '--days-old=90',
            stdout=out
        )
        
        # Проверяем результат
        output = out.getvalue()
        assert '=== DRY RUN режим ===' in output
        assert 'Будет помечено как брошенные: 1 корзин' in output
        assert 'Будет удалено старых корзин: 1' in output
        
        # Проверяем что ничего не изменилось в БД
        active_count = Cart.objects.filter(status=CartStatus.ACTIVE).count()
        abandoned_count = Cart.objects.filter(status=CartStatus.ABANDONED).count()
        
        assert active_count == 1  # Корзина осталась активной
        assert abandoned_count == 1  # Корзина осталась брошенной
        
    def test_default_behavior_without_options(self, user):
        """Тест поведения по умолчанию без опций."""
        now = timezone.now() 
        
        # Создаем истекшую активную корзину
        expired_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ACTIVE,
            expires_at=now - timedelta(hours=1)
        )
        
        # Создаем старую брошенную корзину
        old_date = now - timedelta(days=100)
        old_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            updated_at=old_date
        )
        
        out = StringIO()
        
        # Выполняем команду без опций (должно выполнить обе операции)
        call_command('cleanup_carts', stdout=out)
        
        # Проверяем результат
        output = out.getvalue()
        assert 'Помечено как брошенные:' in output
        assert 'Удалено старых корзин:' in output
        assert 'Очистка завершена' in output
        
        # Проверяем изменения в БД
        expired_cart.refresh_from_db()
        assert expired_cart.status == CartStatus.ABANDONED
        
        # Старая корзина должна быть удалена
        assert not Cart.objects.filter(id=old_cart.id).exists()
        
    def test_command_handles_empty_database(self):
        """Команда должна корректно работать с пустой БД."""
        out = StringIO()
        
        # Выполняем команду на пустой БД
        call_command('cleanup_carts', stdout=out)
        
        # Проверяем что команда выполнилась без ошибок
        output = out.getvalue()
        assert 'Помечено как брошенные: 0 корзин' in output
        assert 'Удалено старых корзин: 0' in output
        assert 'Очистка завершена' in output
        
    def test_combined_options(self, user):
        """Тест комбинации опций --mark-abandoned и --delete-old."""
        now = timezone.now()
        
        # Создаем истекшую активную корзину
        expired_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ACTIVE,
            expires_at=now - timedelta(hours=1)
        )
        
        # Создаем старую брошенную корзину
        old_date = now - timedelta(days=100)
        old_cart = baker.make(
            Cart,
            user=user,
            status=CartStatus.ABANDONED,
            updated_at=old_date
        )
        
        out = StringIO()
        
        # Выполняем команду с обеими опциями
        call_command(
            'cleanup_carts', 
            '--mark-abandoned', 
            '--delete-old', 
            '--days-old=90',
            stdout=out
        )
        
        # Проверяем результат
        output = out.getvalue()
        assert 'Помечено как брошенные: 1 корзин' in output
        assert 'Удалено старых корзин: 1' in output
        
        # Проверяем изменения в БД
        expired_cart.refresh_from_db()
        assert expired_cart.status == CartStatus.ABANDONED
        assert not Cart.objects.filter(id=old_cart.id).exists()
