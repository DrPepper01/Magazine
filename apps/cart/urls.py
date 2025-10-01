from django.urls import path
from .views import CartDetailView, CartItemView

urlpatterns = [
    path('cart/', CartDetailView.as_view(), name='cart-detail'),
    path('cart/items/', CartItemView.as_view(), name='cart-items'),
    path('cart/items/<int:product_id>/', CartItemView.as_view(), name='cart-item-detail'),
] 