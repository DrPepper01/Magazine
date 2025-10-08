from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import Cart, CartItem


class CartItemInline(admin.TabularInline):
    """Инлайн для управления позициями корзины."""
    model = CartItem
    extra = 0
    readonly_fields = ('price_at_time', 'get_product_link', 'get_item_total')
    fields = ('get_product_link', 'quantity', 'price_at_time', 'discount_amount', 'get_item_total', 'notes')
    
    def get_product_link(self, obj):
        """Ссылка на товар в админке каталога."""
        if obj.product:
            url = reverse('admin:catalog_product_change', args=[obj.product.pk])
            return format_html('<a href="{}" target="_blank">{}</a>', url, obj.product.name)
        return "Товар удален"
    get_product_link.short_description = "Товар"
    
    def get_item_total(self, obj):
        """Итоговая стоимость позиции."""
        if obj.pk:  # Только для существующих объектов
            total = (obj.price_at_time - obj.discount_amount) * obj.quantity
            return f"{total:.2f} ₽"
        return "-"
    get_item_total.short_description = "Итого"


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    """Админка для управления корзинами."""
    
    list_display = (
        'id', 
        'get_owner', 
        'status', 
        'get_items_count', 
        'get_total_sum',
        'created_at', 
        'expires_at',
        'is_expired'
    )
    
    list_filter = (
        'status', 
        'created_at', 
        'expires_at'
    )
    
    search_fields = (
        'user__username', 
        'user__email', 
        'session_key'
    )
    
    readonly_fields = (
        'created_at', 
        'updated_at', 
        'get_items_count', 
        'get_total_sum',
        'get_owner_link'
    )
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('get_owner_link', 'session_key', 'status')
        }),
        ('Даты', {
            'fields': ('created_at', 'updated_at', 'expires_at')
        }),
        ('Статистика', {
            'fields': ('get_items_count', 'get_total_sum'),
            'classes': ('collapse',)
        })
    )
    
    inlines = [CartItemInline]
    
    actions = ['mark_as_abandoned', 'extend_expiration']
    
    def get_owner(self, obj):
        """Владелец корзины."""
        if obj.user:
            return f"{obj.user.username} ({obj.user.email})"
        return f"Анонимный ({obj.session_key[:8]}...)"
    get_owner.short_description = "Владелец"
    
    def get_owner_link(self, obj):
        """Ссылка на пользователя в админке."""
        if obj.user:
            url = reverse('admin:auth_user_change', args=[obj.user.pk])
            return format_html('<a href="{}" target="_blank">{} ({})</a>', 
                             url, obj.user.username, obj.user.email)
        return f"Анонимный пользователь ({obj.session_key})"
    get_owner_link.short_description = "Владелец"
    
    def get_items_count(self, obj):
        """Количество товаров в корзине."""
        count = obj.items.count()
        if count > 0:
            return format_html('<span style="color: green;">{} поз.</span>', count)
        return format_html('<span style="color: gray;">Пустая</span>')
    get_items_count.short_description = "Товаров"
    
    def get_total_sum(self, obj):
        """Общая стоимость корзины."""
        total = sum(
            (item.price_at_time - item.discount_amount) * item.quantity 
            for item in obj.items.all()
        )
        if total > 0:
            return f"{total:.2f} ₽"
        return "0.00 ₽"
    get_total_sum.short_description = "Сумма"
    
    def is_expired(self, obj):
        """Статус истечения корзины."""
        if not obj.expires_at:
            return "-"
        
        from django.utils import timezone
        if obj.expires_at < timezone.now():
            return format_html('<span style="color: red;">Истекла</span>')
        return format_html('<span style="color: green;">Активна</span>')
    is_expired.short_description = "Статус"
    
    def mark_as_abandoned(self, request, queryset):
        """Массовое действие: пометить корзины как брошенные."""
        updated = queryset.update(status='abandoned')
        self.message_user(request, f"Помечено как брошенные: {updated} корзин(ы)")
    mark_as_abandoned.short_description = "Пометить как брошенные"
    
    def extend_expiration(self, request, queryset):
        """Массовое действие: продлить срок истечения на 30 дней."""
        from django.utils import timezone
        from datetime import timedelta
        
        new_expiration = timezone.now() + timedelta(days=30)
        updated = queryset.update(expires_at=new_expiration)
        self.message_user(request, f"Продлен срок для {updated} корзин(ы) до {new_expiration.strftime('%d.%m.%Y')}")
    extend_expiration.short_description = "Продлить на 30 дней"


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    """Админка для отдельных позиций корзины."""
    
    list_display = (
        'id',
        'get_cart_link',
        'get_product_link', 
        'quantity', 
        'price_at_time', 
        'discount_amount',
        'get_total'
    )
    
    list_filter = (
        'cart__status',
        'price_at_time',
        'quantity'
    )
    
    search_fields = (
        'product__name',
        'cart__user__username',
        'notes'
    )
    
    readonly_fields = (
        'get_cart_link',
        'get_product_link',
        'get_total'
    )
    
    def get_cart_link(self, obj):
        """Ссылка на корзину."""
        url = reverse('admin:cart_cart_change', args=[obj.cart.pk])
        return format_html('<a href="{}" target="_blank">Корзина #{}</a>', url, obj.cart.pk)
    get_cart_link.short_description = "Корзина"
    
    def get_product_link(self, obj):
        """Ссылка на товар."""
        if obj.product:
            url = reverse('admin:catalog_product_change', args=[obj.product.pk])
            return format_html('<a href="{}" target="_blank">{}</a>', url, obj.product.name)
        return "Товар удален"
    get_product_link.short_description = "Товар"
    
    def get_total(self, obj):
        """Итоговая стоимость позиции."""
        total = (obj.price_at_time - obj.discount_amount) * obj.quantity
        return f"{total:.2f} ₽"
    get_total.short_description = "Итого"
