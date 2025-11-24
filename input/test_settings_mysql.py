SECRET_KEY = 'test-secret'
DEBUG = True
INSTALLED_APPS = [
    'myapp.apps.MyAppConfig',
]
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'db',
        'HOST': '1.2.3.4',
        'PORT': '3306',
        'USER': 'root',
        'PASSWORD': 'pass',
    }
}
ENABLE_DB_WARMUP = False
