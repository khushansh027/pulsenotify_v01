# This import ensures the Celery app is loaded when Django starts.
# Without it, @shared_task decorators in tasks.py would not be registered
# until something explicitly imported celery.py — which would be too late.
from .celery import app as celery_app

__all__ = ('celery_app',)
