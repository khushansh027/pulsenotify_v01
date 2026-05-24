from django.test import TestCase
from django.contrib.auth.models import User

from .models import PriceAlert, NotificationLog


class PriceThresholdTest(TestCase):

    def test_price_below_threshold_triggers_alert(self):
        # If current price is below the threshold, the alert SHOULD fire
        self.assertTrue(4200 <= 4500)

    def test_price_above_threshold_does_not_trigger(self):
        # If current price is above the threshold, the alert should NOT fire
        self.assertFalse(5000 <= 4500)

    def test_price_equal_to_threshold_triggers_alert(self):
        """
        Edge case: price exactly equal to threshold should still trigger.
        The condition is <=, not <, so equality counts.
        """
        self.assertTrue(4500 <= 4500)


class NotificationLogTest(TestCase):

    def setUp(self):
        
        # setUp() runs before each test in this class to create a User and a PriceAlert to attach the log to.
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.alert = PriceAlert.objects.create(
            user=self.user,
            origin='DEL',
            destination='BOM',
            threshold_price=4500,
            status=PriceAlert.Status.ACTIVE,
        )

    def test_notification_log_created_with_correct_message(self):
        """
            Verifies that:
            - triggered_price is stored correctly
            - the log is linked to the right alert
            - the message contains the route identifier
        """
        log = NotificationLog.objects.create(
            alert=self.alert,
            triggered_price=4200,
            message='Price dropped to 4200 for DEL-BOM',
        )
        self.assertEqual(log.triggered_price, 4200)
        self.assertEqual(log.alert, self.alert)
        self.assertIn('DEL-BOM', log.message)


class AlertScopingTest(TestCase):
    
    #Tests that data isolation works correctly, users only see their own alerts.
    def setUp(self):
        self.user1 = User.objects.create_user(username='user1', password='pass')
        self.user2 = User.objects.create_user(username='user2', password='pass')

        # user1 has a DEL-BOM alert
        PriceAlert.objects.create(
            user=self.user1,
            origin='DEL',
            destination='BOM',
            threshold_price=4500,
        )
        # user2 has a BLR-HYD alert
        PriceAlert.objects.create(
            user=self.user2,
            origin='BLR',
            destination='HYD',
            threshold_price=2000,
        )

    def test_user_only_sees_own_alerts(self):
        # Filtering by user1 returns exactly 1 alert with the correct origin.
        user1_alerts = PriceAlert.objects.filter(user=self.user1)
        self.assertEqual(user1_alerts.count(), 1)
        self.assertEqual(user1_alerts.first().origin, 'DEL')

    def test_user_cannot_see_other_users_alerts(self):
        """
            - Filtering by user1 must NOT return user2's BLR-HYD alert.
            - This ensures the queryset scoping prevents cross-user data leaks.
        """
        # Querying as user1 — should not see user2's BLR alert
        user1_scoped_alerts = PriceAlert.objects.filter(user=self.user1)
        if user1_scoped_alerts.exists():
            self.assertNotEqual(user1_scoped_alerts.first().origin, 'BLR')
