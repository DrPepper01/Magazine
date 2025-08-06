from django.db import models
from .querysets import OrderQuerySet


class OrderManager(models.Manager):
    def get_queryset(self):
        return OrderQuerySet(self.model, using=self._db)

    def by_user(self, user):
        return self.get_queryset().by_user(user)

    def paid(self):
        return self.get_queryset().paid()

    def pending(self):
        return self.get_queryset().pending()

    def delivered(self):
        return self.get_queryset().delivered()

    def recent(self):
        return self.get_queryset().recent()
