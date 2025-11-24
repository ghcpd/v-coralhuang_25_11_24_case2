import os
import pytest

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'test_settings')

import django  # noqa: E402


def test_startup_uses_hardcoded_mysql_connection():
    """Should fail due to hardcoded MySQL when using SQLite settings."""
    with pytest.raises(Exception) as exc:
        django.setup()
    assert '1.2.3.4' in str(exc.value) or 'access' in str(exc.value).lower()

# Minimal failing case for debugging.
