"""Management команда для очистки корзин.

Запуск:
    python manage.py cleanup_carts
    python manage.py cleanup_carts --days-old=60 --mark-abandoned
"""
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.cart.services.cart_lifecycle import (
    mark_abandoned_carts, 
    cleanup_old_carts,
    get_cart_analytics
)


class Command(BaseCommand):
    help = 'Очистка и управление жизненным циклом корзин'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days-old',
            type=int,
            default=90,
            help='Возраст корзин в днях для удаления (по умолчанию 90)'
        )
        
        parser.add_argument(
            '--mark-abandoned',
            action='store_true',
            help='Пометить истекшие корзины как ABANDONED'
        )
        
        parser.add_argument(
            '--delete-old',
            action='store_true', 
            help='Удалить старые брошенные корзины'
        )
        
        parser.add_argument(
            '--analytics',
            action='store_true',
            help='Показать аналитику по корзинам'
        )
        
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Показать что будет сделано без реального выполнения'
        )

    def handle(self, *args, **options):
        """Выполнить очистку корзин согласно переданным параметрам."""
        
        if options['analytics']:
            self._show_analytics()
            return
            
        if options['dry_run']:
            self._dry_run(options)
            return
            
        results = []
        
        if options['mark_abandoned']:
            abandoned_count = mark_abandoned_carts()
            results.append(f"Помечено как брошенные: {abandoned_count} корзин")
            
        if options['delete_old']:
            deleted_count = cleanup_old_carts(days_old=options['days_old'])
            results.append(f"Удалено старых корзин: {deleted_count}")
            
        if not results:
            # По умолчанию выполняем обе операции
            abandoned_count = mark_abandoned_carts()
            deleted_count = cleanup_old_carts(days_old=options['days_old'])
            results = [
                f"Помечено как брошенные: {abandoned_count} корзин",
                f"Удалено старых корзин: {deleted_count}"
            ]
            
        for result in results:
            self.stdout.write(self.style.SUCCESS(result))
            
        self.stdout.write(
            self.style.SUCCESS(f'Очистка завершена в {timezone.now()}')
        )

    def _show_analytics(self):
        """Показать аналитику по корзинам."""
        stats = get_cart_analytics()
        
        self.stdout.write(self.style.HTTP_INFO('\n=== Аналитика корзин ==='))
        self.stdout.write(f"Активные корзины: {stats['active_carts']}")
        self.stdout.write(f"Брошенные корзины: {stats['abandoned_carts']}")  
        self.stdout.write(f"Конвертированные корзины: {stats['converted_carts']}")
        self.stdout.write(f"Анонимные корзины: {stats['anonymous_carts']}")
        self.stdout.write(f"Пользовательские корзины: {stats['user_carts']}")
        
    def _dry_run(self, options):
        """Показать что будет сделано без реального выполнения."""
        from apps.cart.models import Cart, CartStatus
        from datetime import timedelta
        
        self.stdout.write(self.style.WARNING('\n=== DRY RUN режим ==='))
        
        if options['mark_abandoned']:
            now = timezone.now()
            expired_count = Cart.objects.filter(
                status=CartStatus.ACTIVE,
                expires_at__lt=now
            ).count()
            self.stdout.write(f"Будет помечено как брошенные: {expired_count} корзин")
            
        if options['delete_old']:
            cutoff_date = timezone.now() - timedelta(days=options['days_old'])
            old_count = Cart.objects.filter(
                status=CartStatus.ABANDONED,
                updated_at__lt=cutoff_date
            ).count()
            self.stdout.write(f"Будет удалено старых корзин: {old_count}")
