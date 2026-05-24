"""
base.py — Shared settings for all environments (local, production).

Sensitive values (SECRET_KEY, DB credentials, Redis URL) are read from .env.
This file is safe to commit because it contains no secrets.
"""
from pathlib import Path
from datetime import timedelta

import environ

# BASE_DIR points to the project root (where manage.py lives)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Initialise django-environ and read the .env file
env = environ.Env()
environ.Env.read_env(BASE_DIR / '.env')

# ─── Core ─────────────────────────────────────────────────────────────────────

SECRET_KEY = env('SECRET_KEY')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',           # Required by DRF for Permission model
    'django.contrib.contenttypes',   # Required by django.contrib.auth
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt',
    'pulse.apps.PulseConfig',        # Our app — explicit AppConfig so signals load
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'pulsenotify.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'pulsenotify.wsgi.application'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

STATIC_URL = '/static/'

# ─── DRF + JWT ────────────────────────────────────────────────────────────────

REST_FRAMEWORK = {
    # Every endpoint requires a valid JWT by default.
    # Public endpoints override this with authentication_classes = []
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=24),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}

# ─── Celery ───────────────────────────────────────────────────────────────────

# Redis is the message broker — tasks go into a Redis queue,
# the Celery worker picks them up and executes them.
CELERY_BROKER_URL = env('CELERY_BROKER_URL', default='redis://localhost:6379/0')
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND', default='redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'

# Beat schedule — check_prices runs every 60 seconds automatically.
# Nobody calls this manually; Celery Beat wakes it up on the schedule.
CELERY_BEAT_SCHEDULE = {
    'check-flight-prices-every-minute': {
        'task': 'pulse.tasks.check_prices',
        'schedule': 60.0,  # seconds
    },
}
