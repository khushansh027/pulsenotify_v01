from django.apps import AppConfig


class PulseConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'pulse'

    def ready(self):
        """
        Django calls ready() once when the app finishes loading.
        We import signals here so the @receiver decorators in signals.py
        get registered. Without this import, the post_save signal on User
        would never fire and UserProfiles would not be auto-created.
        """
        import pulse.signals  # noqa: F401
