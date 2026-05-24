from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        USER = 'user', 'User'

    # OneToOneField used because each User gets exactly one UserProfile, no duplicates
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"


#When the price drops to or below threshold_price, a notification fires.
class PriceAlert(models.Model):

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'         # Being checked every 60s
        INACTIVE = 'inactive', 'Inactive'   # Soft-deleted by the user
        TRIGGERED = 'triggered', 'Triggered' # Notification already sent

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
    origin = models.CharField(max_length=10)      
    destination = models.CharField(max_length=10) 
    threshold_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.origin}-{self.destination} @ ₹{self.threshold_price}'


class NotificationLog(models.Model):
    # An immutable record written each time a price alert is triggered.

    # CASCADE because if the PriceAlert is deleted, its logs go too
    alert = models.ForeignKey(PriceAlert, on_delete=models.CASCADE, related_name='notifications')
    triggered_price = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.TextField()  # e.g. 'Price dropped to ₹3900 for DEL-BOM'
    notified_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.alert} at ₹{self.triggered_price}"
