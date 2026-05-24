"""
celery.py — Creates the Celery application instance.

This file is imported by pulsenotify/__init__.py so it loads
every time Django starts, ensuring tasks are always registered.
"""
import os
from celery import Celery

# Tell Celery which Django settings module to use.
# This must be set before Celery reads any Django config.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pulsenotify.settings.local')

# Create the Celery app. 'pulsenotify' is just the app name shown in logs.
app = Celery('pulsenotify')

# Read Celery config from Django settings.
# namespace='CELERY' means Celery only looks at settings prefixed with CELERY_
# e.g. CELERY_BROKER_URL, CELERY_BEAT_SCHEDULE
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks.py in every installed app.
# This is how Celery finds pulse/tasks.py without you having to import it manually.
app.autodiscover_tasks()
