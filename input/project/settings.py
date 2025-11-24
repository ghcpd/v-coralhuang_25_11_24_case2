import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))

SECRET_KEY = 'dev-secret'
DEBUG = True

INSTALLED_APPS = [
    'myapp.apps.MyAppConfig',
]

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.environ.get('SQLITE_DB', ':memory:'),
    }
}

ALLOWED_HOSTS = ['*']

ROOT_URLCONF = None
