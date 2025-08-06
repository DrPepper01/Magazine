from django.db import models
from .querysets import CartQuerySet


class CartManager(models.Manager):
    def get_queryset(self):
        return CartQuerySet(self.model, using=self._db)

    def for_user(self, user):
        return self.get_queryset().for_user(user)

    def for_session(self, session_key):
        return self.get_queryset().for_session(session_key)

    def active(self):
        return self.get_queryset().active()
