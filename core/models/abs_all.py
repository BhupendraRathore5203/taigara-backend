from django.db import models




class TimeStampedModel(models.Model):
    """Abstract base class for timestamp fields."""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ['-created_at']


class ActiveModel(models.Model):
    """Abstract base class for active/inactive status."""
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True


class SingletonModel(models.Model):
    """Singleton Model - ensures only one instance exists."""
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.__class__.objects.exclude(id=self.id).delete()
        super(SingletonModel, self).save(*args, **kwargs)

    @classmethod
    def load(cls):
        try:
            return cls.objects.get()
        except cls.DoesNotExist:
            return cls()