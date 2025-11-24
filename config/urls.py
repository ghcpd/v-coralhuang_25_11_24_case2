"""URL Configuration for the warmup-fix project."""

from django.urls import path
from django.http import JsonResponse


def health_check(request):
    """Simple health check endpoint."""
    return JsonResponse({'status': 'ok', 'message': 'Application is running'})


urlpatterns = [
    path('health/', health_check, name='health'),
]
