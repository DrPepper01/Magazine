from django.contrib.auth.models import UserManager
from django.db import models


class CustomUserQuerySet(models.QuerySet):
    def admins(self):
        return self.filter(role='admin')

    def customers(self):
        return self.filter(role='customer')

    def with_verified_email(self):
        return self.filter(is_email_verified=True)


class CustomUserManager(UserManager):
    def get_queryset(self):
        return CustomUserQuerySet(self.model, using=self._db)

    def admins(self):
        return self.get_queryset().admins()

    def customers(self):
        return self.get_queryset().customers()

    def with_verified_email(self):
        return self.get_queryset().with_verified_email()
