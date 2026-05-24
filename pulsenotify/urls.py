from django.urls import path, include

urlpatterns = [
    # All API routes are prefixed with /api/
    # Nothing is mounted at root — hitting / will return 404, which is expected
    path('api/', include('pulse.urls')),
]
