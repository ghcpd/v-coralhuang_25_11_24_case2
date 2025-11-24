"""Models for myapp."""
from django.db import models


class HealthCheck(models.Model):
    """Simple model for app health checks."""
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'myapp'
