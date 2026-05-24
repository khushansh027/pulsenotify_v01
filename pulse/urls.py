from django.urls import path

from .views import (
    RegisterView,
    LoginView,
    PriceAlertListCreateView,
    PriceAlertDeleteView,
    FlightPriceView,
    AdminSummaryView,
)

urlpatterns = [
    # ── Auth (public)
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='login'),

    # ── Price Alerts (JWT required)
    path('alerts/', PriceAlertListCreateView.as_view(), name='alerts'),
    path('alerts/<int:pk>/', PriceAlertDeleteView.as_view(), name='alert-delete'),

    # ── Mock Price Feed (public — called by Celery internally)
    path('flights/price/', FlightPriceView.as_view(), name='flight-price'),

    # ── Admin (JWT + Admin role required)
    path('admin/summary/', AdminSummaryView.as_view(), name='admin-summary'),
]
