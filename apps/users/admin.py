from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, UserProfile


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ('username', 'email', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('role', 'phone', 'is_email_verified')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('role', 'phone', 'is_email_verified')}),
    )
    search_fields = ('username', 'email')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('get_username', 'birth_date', 'language', 'get_phone', 'telegram')
    search_fields = ('user__username', 'user__phone', 'telegram')

    @admin.display(description='Username')
    def get_username(self, obj):
        return obj.user.username if obj.user else "-"

    @admin.display(description='Phone')
    def get_phone(self, obj):
        return obj.user.phone if obj.user else "-"
