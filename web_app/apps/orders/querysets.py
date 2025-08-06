from django.db import models


class OrderQuerySet(models.QuerySet):
    def by_user(self, user):
        return self.filter(user=user)

    def pending(self):
        return self.filter(status='pending')

    def paid(self):
        return self.filter(status='paid')

    def delivered(self):
        return self.filter(status='delivered')

    def cancelled(self):
        return self.filter(status='cancelled')

    def recent(self):
        return self.order_by('-created_at')
