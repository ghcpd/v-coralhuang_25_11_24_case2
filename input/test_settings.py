SECRET_KEY = 'test-secret'
DEBUG = True
INSTALLED_APPS = [
    'myapp.apps.MyAppConfig',  # Triggers the ready() with hardcoded MySQL
]
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}
