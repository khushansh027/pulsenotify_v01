import random

from django.contrib.auth import authenticate
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import PriceAlert, NotificationLog, UserProfile
from .permissions import IsAdminUser
from .serializers import RegisterSerializer, LoginSerializer, PriceAlertSerializer


# ────────────────────────────────────────────AUTH VIEWS────────────────────────────────────────────────

class RegisterView(APIView):
    """
        - POST /api/auth/register/
    """
    authentication_classes = []  # Override the global JWT requirement
    permission_classes = []      # No permission check on this public endpoint

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # create_user() is called inside serializer.save()
        # The post_save signal fires here and creates the UserProfile
        user = serializer.save()

        # get_or_create is a fallback: if the signal didn't fire for any reason
        # we get a profile rather than a 500 error
        profile, _ = UserProfile.objects.get_or_create(user=user)

        # Generate JWT token — RefreshToken.for_user() creates both access + refresh
        refresh = RefreshToken.for_user(user)

        return Response({
            'username': user.username,
            'access': str(refresh.access_token),
            'role': profile.role,
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """
        - POST /api/auth/login/
        - Returns a fresh JWT token on valid credentials.
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # authenticate() checks the credentials against the database.
        # It returns the User object if valid, or None if not.
        # It also handles password hashing internally — we never compare plain text.
        user = authenticate(
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password'],
        )

        if not user:
            return Response(
                {'error': 'Invalid username or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = RefreshToken.for_user(user)
        return Response({
            'username': user.username,
            'access': str(refresh.access_token),
        }, status=status.HTTP_200_OK)


# ────────────────────────────────────────────ALERT VIEWS───────────────────────────────────────────────

class PriceAlertListCreateView(APIView):
    """
        - GET  /api/alerts/ — List the authenticated user's own alerts only
        - POST /api/alerts/ — Create a new price alert
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Filter by request.user so that users NEVER see each other's alerts
        alerts = PriceAlert.objects.filter(user=request.user)
        serializer = PriceAlertSerializer(alerts, many=True)
        return Response(serializer.data)  # Empty list if no alerts do not send 404

    def post(self, request):
        serializer = PriceAlertSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Pass user=request.user explicitly for security
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class PriceAlertDeleteView(APIView):
    """
        - DELETE /api/alerts/<id>/
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        # First check: does this alert exist at all?
        alert = get_object_or_404(PriceAlert, id=pk)

        # Second check: does this alert belong to the requesting user?
        # We return 404 (not 403) so we don't leak that the alert exists
        if alert.user != request.user:
            return Response({'error': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)

        # Soft delete: set to INACTIVE so Celery Beat skips it
        alert.status = PriceAlert.Status.INACTIVE
        alert.save()

        return Response({'status': 'inactive'}, status=status.HTTP_200_OK)



# ─────────────────────────────────────────────MOCK PRICE VIEWS─────────────────────────────────────────

# Supported routes with (min_price, max_price) ranges in INR
MOCK_PRICES = {
    'DEL-BOM': (3000, 7000),
    'BLR-HYD': (1500, 4000),
    'DEL-BLR': (4000, 9000),
    'BOM-GOA': (2000, 5000),
}


class FlightPriceView(APIView):
    """
        - GET /api/flights/price/?route=DEL-BOM
    """
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        route = request.GET.get('route', '')
        price_range = MOCK_PRICES.get(route)

        if not price_range:
            return Response(
                {'error': f'Route "{route}" not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # random.randint returns a random integer between min and max (inclusive)
        # This simulates real flight prices that change every time you check
        price = random.randint(*price_range)
        return Response({'route': route, 'price': price})


# ───────────────────────────────────────ADMIN SUMMARY VIEWS────────────────────────────────────────────

class AdminSummaryView(APIView):
    """
        - GET /api/admin/summary/
        - All counts are done in the database with aggregate() and annotate(), never with Python loops over querysets.
    """
    permission_classes = [IsAdminUser]

    def get(self, request):
        # used aggregate() as it runs a single SQL query. eg: SELECT COUNT(*) WHERE status=...
        alert_stats = PriceAlert.objects.aggregate(
            total_alerts=Count('id'),
            active_alerts=Count('id', filter=Q(status=PriceAlert.Status.ACTIVE)),
            triggered_alerts=Count('id', filter=Q(status=PriceAlert.Status.TRIGGERED)),
        )

        total_notifications = NotificationLog.objects.aggregate(
            total=Count('id')
        )['total']

        # values().annotate() = GROUP BY origin, destination COUNT(*)
        top_routes_qs = (
            PriceAlert.objects
            .values('origin', 'destination')
            .annotate(alert_count=Count('id'))
            .order_by('-alert_count')[:5]
        )

        # Transform the queryset into a list of dicts with 'route' and 'alert_count' keys for the response
        top_routes = [
            {
                'route': f"{r['origin']}-{r['destination']}",
                'alert_count': r['alert_count'],
            }
            for r in top_routes_qs
        ]

        return Response({
            'total_alerts': alert_stats['total_alerts'],
            'active_alerts': alert_stats['active_alerts'],
            'triggered_alerts': alert_stats['triggered_alerts'],
            'total_notifications': total_notifications,
            'top_routes': top_routes,
        })
