"""
tasks.py : The two Celery background tasks that power PulseNotify.

check_prices:   Runs on a schedule (every 60s via Celery Beat).
                Fetches current prices and fires send_notification if a threshold is hit.

send_notification: Runs asynchronously (called with .delay()).
                   Writes a NotificationLog and marks the alert as TRIGGERED.
"""
import requests
from celery import shared_task

from .models import PriceAlert, NotificationLog


@shared_task
def check_prices():
    """
        - Celery Beat task — the engine of PulseNotify.

        - Why @shared_task instead of @app.task?
            @shared_task doesn't need a direct reference to the Celery app object.
            This avoids circular import issues between tasks.py and celery.py.
            The 'shared' means 'use whatever Celery app is running'.

        - Flow:
            1. Get all ACTIVE alerts and their unique routes
            2. For each route, call the mock price endpoint with requests.get()
            3. Compare the price against each alert's threshold
            4. Fire send_notification.delay() if the price is low enough
    """
    
    active_alerts = PriceAlert.objects.filter(status=PriceAlert.Status.ACTIVE)
    routes = active_alerts.values_list('origin', 'destination').distinct()

    for origin, destination in routes:
        route = f'{origin}-{destination}'

        # Call the internal mock price feed
        # This is the backend-to-backend call pattern.
        try:
            response = requests.get(
                'http://localhost:8000/api/flights/price/',
                params={'route': route},
                timeout=5,  # Don't wait more than 5 seconds
            )
        except requests.RequestException:
            # Server not reachable (e.g. runserver isn't running yet) — skip this route
            continue

        if response.status_code != 200:
            continue  # Route not found in mock data — skip

        current_price = response.json().get('price')
        if current_price is None:
            continue

        # Check each alert for this route
        route_alerts = active_alerts.filter(origin=origin, destination=destination)

        for alert in route_alerts:
            # The core rule: notify if current price is AT or BELOW the threshold
            if current_price <= float(alert.threshold_price):
                # .delay() hands the task to the Celery WORKER & immediately returns without waiting for it to finish.
                # This allows check_prices to continue processing other alerts without delay.
                # The send_notification task will run in the background and write the log when it's done.
                send_notification.delay(alert.id, current_price)


@shared_task
def send_notification(alert_id, triggered_price):
    # Celery Worker task — runs asynchronously after check_prices calls using .delay().
    
    # Fetch the alert
    try:
        alert = PriceAlert.objects.get(id=alert_id)
    except PriceAlert.DoesNotExist:
        return  # Alert gone, nothing to do, not an error

    # Build the notification message
    message = (
        f'Price alert triggered! {alert.origin}-{alert.destination} '
        f'is now ₹{triggered_price} — below your threshold of ₹{alert.threshold_price}'
    )

    # Write the log for permanent record of this notification
    NotificationLog.objects.create(
        alert=alert,
        triggered_price=triggered_price,
        message=message,
    )

    # Mark the alert as TRIGGERED so check_prices skips it next cycle.
    alert.status = PriceAlert.Status.TRIGGERED
    alert.save()
