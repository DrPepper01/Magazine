from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    """Инлайн для управления позициями заказа."""
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'get_product_link', 'quantity', 'price', 'get_item_total')
    fields = ('get_product_link', 'quantity', 'price', 'get_item_total')
    can_delete = False
    
    def get_product_link(self, obj):
        """Ссылка на товар в каталоге."""
        if obj.product:
            url = reverse('admin:catalog_product_change', args=[obj.product.pk])
            return format_html('<a href="{}" target="_blank">{}</a>', url, obj.product.name)
        return "Товар удален"
    get_product_link.short_description = "Товар"
    
    def get_item_total(self, obj):
        """Итоговая стоимость позиции."""
        if obj.pk:  # Только для существующих объектов
            total = obj.price * obj.quantity
            return f"{total:.2f} ₽"
        return "-"
    get_item_total.short_description = "Итого"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """Админка для управления заказами."""
    
    list_display = (
        'id', 
        'get_user_info', 
        'full_name', 
        'phone', 
        'get_total_formatted', 
        'get_status_colored', 
        'get_items_count',
        'created_at'
    )
    
    list_filter = (
        'status', 
        'created_at',
        'currency'
    )
    
    search_fields = (
        'full_name', 
        'phone', 
        'address',
        'order_number'
    )
    
    readonly_fields = (
        'created_at',
        'updated_at', 
        'total_amount', 
        'paid_at', 
        'delivered_at',
        'get_user_link',
        'get_items_count',
        'get_total_formatted'
    )
    
    fieldsets = (
        ('Информация о заказе', {
            'fields': ('order_number', 'get_user_link', 'created_at', 'updated_at')
        }),
        ('Контактные данные', {
            'fields': ('full_name', 'phone', 'address')
        }),
        ('Статус и валюта', {
            'fields': ('status', 'currency')
        }),
        ('Финансовая информация', {
            'fields': ('get_total_formatted', 'total_amount', 'paid_at', 'delivered_at'),
            'classes': ('collapse',)
        }),
        ('Статистика', {
            'fields': ('get_items_count',),
            'classes': ('collapse',)
        })
    )
    
    inlines = [OrderItemInline]
    
    actions = ['mark_as_paid', 'mark_as_shipped', 'mark_as_delivered', 'mark_as_cancelled']
    
    def get_user_info(self, obj):
        """Информация о пользователе."""
        if obj.user:
            return f"{obj.user.username}"
        return "Гость"
    get_user_info.short_description = "Пользователь"
    
    def get_user_link(self, obj):
        """Ссылка на пользователя в админке."""
        if obj.user:
            url = reverse('admin:auth_user_change', args=[obj.user.pk])
            return format_html('<a href="{}" target="_blank">{} ({})</a>', 
                             url, obj.user.username, obj.user.email)
        return "Гостевой заказ"
    get_user_link.short_description = "Пользователь"
    
    def get_total_formatted(self, obj):
        """Форматированная сумма заказа."""
        return f"{obj.total_amount:.2f} ₽"
    get_total_formatted.short_description = "Сумма"
    get_total_formatted.admin_order_field = 'total_amount'
    
    def get_status_colored(self, obj):
        """Цветной статус заказа."""
        colors = {
            'pending': 'orange',
            'paid': 'blue',
            'shipped': 'purple',
            'delivered': 'green',
            'cancelled': 'red'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.get_status_display()
        )
    get_status_colored.short_description = "Статус"
    get_status_colored.admin_order_field = 'status'
    
    def get_items_count(self, obj):
        """Количество товаров в заказе."""
        count = obj.items.count()
        total_qty = sum(item.quantity for item in obj.items.all())
        return f"{count} поз. ({total_qty} шт.)"
    get_items_count.short_description = "Товаров"
    
    def mark_as_paid(self, request, queryset):
        """Массовое действие: пометить как оплаченные."""
        from django.utils import timezone
        updated = queryset.filter(status='pending').update(
            status='paid',
            paid_at=timezone.now()
        )
        self.message_user(request, f"Помечено как оплаченные: {updated} заказ(ов)")
    mark_as_paid.short_description = "Пометить как оплаченные"
    
    def mark_as_shipped(self, request, queryset):
        """Массовое действие: пометить как отправленные."""
        updated = queryset.filter(status='paid').update(status='shipped')
        self.message_user(request, f"Помечено как отправленные: {updated} заказ(ов)")
    mark_as_shipped.short_description = "Пометить как отправленные"
    
    def mark_as_delivered(self, request, queryset):
        """Массовое действие: пометить как доставленные."""
        from django.utils import timezone
        updated = queryset.filter(status='shipped').update(
            status='delivered',
            delivered_at=timezone.now()
        )
        self.message_user(request, f"Помечено как доставленные: {updated} заказ(ов)")
    mark_as_delivered.short_description = "Пометить как доставленные"
    
    def mark_as_cancelled(self, request, queryset):
        """Массовое действие: отменить заказы."""
        updated = queryset.exclude(status__in=['delivered', 'cancelled']).update(status='cancelled')
        self.message_user(request, f"Отменено {updated} заказ(ов)")
    mark_as_cancelled.short_description = "Отменить заказы"


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    """Админка для отдельных позиций заказов."""
    
    list_display = (
        'id',
        'get_order_link',
        'get_product_link',
        'quantity', 
        'price',
        'get_total'
    )
    
    list_filter = (
        'order__status',
        'price',
        'quantity'
    )
    
    search_fields = (
        'product__name',
        'order__full_name',
        'order__phone'
    )
    
    readonly_fields = (
        'get_order_link',
        'get_product_link',
        'get_total'
    )
    
    def get_order_link(self, obj):
        """Ссылка на заказ."""
        url = reverse('admin:orders_order_change', args=[obj.order.pk])
        return format_html('<a href="{}" target="_blank">Заказ #{}</a>', url, obj.order.pk)
    get_order_link.short_description = "Заказ"
    
    def get_product_link(self, obj):
        """Ссылка на товар."""
        if obj.product:
            url = reverse('admin:catalog_product_change', args=[obj.product.pk])
            return format_html('<a href="{}" target="_blank">{}</a>', url, obj.product.name)
        return "Товар удален"
    get_product_link.short_description = "Товар"
    
    def get_total(self, obj):
        """Итоговая стоимость позиции."""
        total = obj.price * obj.quantity
        return f"{total:.2f} ₽"
    get_total.short_description = "Итого"
