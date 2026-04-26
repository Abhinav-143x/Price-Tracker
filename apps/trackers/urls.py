from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import (
    TrackerListCreateView,
    TrackerDetailView,
    PriceHistoryView,
    trigger_check,
    toggle_pause,
)

urlpatterns = [
    # Auth (simple JWT — no separate users app needed for this project)
    path("auth/token/", TokenObtainPairView.as_view(), name="token-obtain"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),

    # Trackers CRUD
    path("trackers/", TrackerListCreateView.as_view(), name="tracker-list"),
    path("trackers/<uuid:pk>/", TrackerDetailView.as_view(), name="tracker-detail"),
    path("trackers/<uuid:pk>/history/", PriceHistoryView.as_view(), name="price-history"),
    path("trackers/<uuid:pk>/trigger/", trigger_check, name="trigger-check"),
    path("trackers/<uuid:pk>/pause/", toggle_pause, name="toggle-pause"),
]
