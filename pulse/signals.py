from django.db.models.signals import post_save
from django.contrib.auth.models import User
from django.dispatch import receiver

from .models import UserProfile


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Fires automatically every time a User object is saved.

    The `created` parameter is True only on INSERT (first save), not on UPDATE (e.g. changing a user's email).
    This prevents a duplicate profile from being created every time the user is edited.

    Used a signal instead of creating the profile inside RegisterView because of Separation of concerns.
    The view just creates the User, the signal handles the side effect.
    """
    
    # If the profile was already created by some other code path, get_or_create won't raise an IntegrityError.
    if created:
        UserProfile.objects.get_or_create(user=instance)
