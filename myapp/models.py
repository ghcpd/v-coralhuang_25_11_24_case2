"""Django models for myapp."""

from django.db import models


class ExampleModel(models.Model):
    """Example model to demonstrate migrations."""
    
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'example_model'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
