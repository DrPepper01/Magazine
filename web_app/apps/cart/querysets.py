from django.db import models


class CartQuerySet(models.QuerySet):
    def for_user(self, user):
        return self.filter(user=user)

    def for_session(self, session_key):
        return self.filter(session_key=session_key)

    def active(self):
        return self.filter(items__isnull=False).distinct()
