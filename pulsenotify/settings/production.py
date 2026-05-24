"""
production.py — Production settings.

DEBUG is off, ALLOWED_HOSTS is enforced, all secrets come from env vars.
Switch to this by setting DJANGO_SETTINGS_MODULE=pulsenotify.settings.production
"""
from .base import *  # noqa: F401, F403

DEBUG = False

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=[])

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('DB_NAME'),
        'USER': env('DB_USER'),
        'PASSWORD': env('DB_PASSWORD'),
        'HOST': env('DB_HOST'),
        'PORT': env('DB_PORT', default='5432'),
    }
}
