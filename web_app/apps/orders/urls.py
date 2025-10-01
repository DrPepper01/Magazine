"""
URLs для модуля orders.
Все эндпоинты требуют JWT аутентификации.
"""

from django.urls import path
from .views.order_views import (
    OrderListView,
    OrderDetailView, 
    OrderCreateView,
    OrderStatusUpdateView
)

app_name = 'orders'

urlpatterns = [
    # Список заказов пользователя
    path('', OrderListView.as_view(), name='order_list'),
    
    # Создание заказа
    path('create/', OrderCreateView.as_view(), name='order_create'),
    
    # Детали заказа
    path('<int:order_id>/', OrderDetailView.as_view(), name='order_detail'),
    
    # Обновление статуса заказа (для админов)
    path('<int:order_id>/status/', OrderStatusUpdateView.as_view(), name='order_status_update'),
]
