"""Сервисы управления жизненным циклом корзины.

Включает методы для:
- Обновления expires_at при изменении корзины
- Автоматической очистки истекших корзин
- Перевода корзин в статус ABANDONED
"""
from datetime import datetime, timedelta
from django.utils import timezone
from django.db import transaction

from ..models import Cart, CartStatus
from ..interfaces import ICartRepository
from apps.cart.repos.factory import get_cart_repo


def update_cart_expiration(cart_id: int, days: int = 30) -> None:
    """Обновить время истечения корзины.
    
    Устанавливает expires_at на текущее время + указанное количество дней.
    Вызывается при каждом обновлении корзины.
    
    Параметры
    ---------
    cart_id : int
        Идентификатор корзины.
    days : int, optional
        Количество дней до истечения (по умолчанию 30).
    """
    Cart.objects.filter(id=cart_id).update(
        expires_at=timezone.now() + timedelta(days=days)
    )


@transaction.atomic
def mark_abandoned_carts() -> int:
    """Пометить истекшие корзины как ABANDONED.
    
    Находит все активные корзины с истекшим expires_at
    и переводит их в статус ABANDONED.
    
    Возвращает
    ----------
    int
        Количество корзин, помеченных как брошенные.
    """
    now = timezone.now()
    updated_count = Cart.objects.filter(
        status=CartStatus.ACTIVE,
        expires_at__lt=now
    ).update(status=CartStatus.ABANDONED)
    
    return updated_count


@transaction.atomic  
def cleanup_old_carts(days_old: int = 90) -> int:
    """Удалить старые брошенные корзины.
    
    Удаляет корзины в статусе ABANDONED, которые старше указанного количества дней.
    Анонимные корзины удаляются более агрессивно.
    
    Параметры
    ---------
    days_old : int, optional
        Возраст корзин в днях для удаления (по умолчанию 90).
        
    Возвращает
    ----------
    int
        Количество удаленных корзин.
    """
    cutoff_date = timezone.now() - timedelta(days=days_old)
    
    # Удаляем старые брошенные корзины
    deleted_count, _ = Cart.objects.filter(
        status=CartStatus.ABANDONED,
        updated_at__lt=cutoff_date
    ).delete()
    
    return deleted_count


def get_cart_analytics() -> dict:
    """Получить аналитику по корзинам.
    
    Возвращает
    ----------
    dict
        Словарь с метриками:
        - active_carts: количество активных корзин
        - abandoned_carts: количество брошенных корзин  
        - converted_carts: количество конвертированных корзин
        - anonymous_carts: количество анонимных корзин
        - user_carts: количество пользовательских корзин
    """
    from django.db.models import Count, Q
    
    stats = Cart.objects.aggregate(
        active_carts=Count('id', filter=Q(status=CartStatus.ACTIVE)),
        abandoned_carts=Count('id', filter=Q(status=CartStatus.ABANDONED)),
        converted_carts=Count('id', filter=Q(status=CartStatus.CONVERTED)),
        anonymous_carts=Count('id', filter=Q(user__isnull=True)),
        user_carts=Count('id', filter=Q(user__isnull=False))
    )
    
    return stats
