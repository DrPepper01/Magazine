"""Сервисы управления жизненным циклом корзины.

Включает методы для:
- Обновления expires_at при изменении корзины
- Автоматической очистки истекших корзин
- Перевода корзин в статус ABANDONED

Соблюдает принципы чистой архитектуры:
- Работает только с доменными сущностями
- Использует интерфейсы репозиториев
- Не знает о деталях ORM
"""
from datetime import datetime, timedelta
from django.utils import timezone
from typing import Dict

from ..interfaces import ICartRepository
from ..repos.factory import get_cart_repo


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
    cart_repo: ICartRepository = get_cart_repo()
    expires_at = timezone.now() + timedelta(days=days)
    cart_repo.update_cart_expiration(cart_id, expires_at)


def mark_abandoned_carts() -> int:
    """Пометить истекшие корзины как ABANDONED.
    
    Находит все активные корзины с истекшим expires_at
    и переводит их в статус ABANDONED.
    
    Возвращает
    ----------
    int
        Количество корзин, помеченных как брошенные.
    """
    cart_repo: ICartRepository = get_cart_repo()
    now = timezone.now()
    
    # Находим истекшие активные корзины
    expired_carts = cart_repo.find_expired_active_carts(now)
    
    if not expired_carts:
        return 0
    
    # Получаем ID для обновления
    cart_ids = [cart.id.value for cart in expired_carts]
    
    # Помечаем как брошенные
    return cart_repo.mark_carts_as_abandoned(cart_ids)
  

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
    cart_repo: ICartRepository = get_cart_repo()
    cutoff_date = timezone.now() - timedelta(days=days_old)
    
    # Удаляем старые брошенные корзины через репозиторий
    return cart_repo.delete_old_abandoned_carts(cutoff_date)


def get_cart_analytics() -> Dict[str, int]:
    """Получить аналитику по корзинам.
    
    Возвращает
    ----------
    Dict[str, int]
        Словарь с метриками:
        - active_carts: количество активных корзин
        - abandoned_carts: количество брошенных корзин  
        - converted_carts: количество конвертированных корзин
        - anonymous_carts: количество анонимных корзин
        - user_carts: количество пользовательских корзин
    """
    cart_repo: ICartRepository = get_cart_repo()
    return cart_repo.get_cart_analytics()
