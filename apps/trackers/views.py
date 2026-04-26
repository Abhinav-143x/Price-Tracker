from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from .models import URLTracker, PriceHistory
from .serializers import URLTrackerSerializer, URLTrackerListSerializer, PriceHistorySerializer


@extend_schema(tags=["Trackers"])
class TrackerListCreateView(generics.ListCreateAPIView):
    """List all trackers for the current user, or create a new one."""
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return URLTrackerSerializer
        return URLTrackerListSerializer

    def get_queryset(self):
        return URLTracker.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        tracker = serializer.save()
        # Immediately enqueue a scrape so the user sees data quickly
        from .tasks import trigger_scrape
        trigger_scrape.delay(str(tracker.id))


@extend_schema(tags=["Trackers"])
class TrackerDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Get, update or delete a specific tracker."""
    serializer_class = URLTrackerSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return URLTracker.objects.filter(user=self.request.user)


@extend_schema(tags=["Trackers"])
class PriceHistoryView(generics.ListAPIView):
    """Full price history for a tracker (paginated)."""
    serializer_class = PriceHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return PriceHistory.objects.filter(
            tracker__user=self.request.user,
            tracker_id=self.kwargs["pk"],
        )


@extend_schema(
    tags=["Trackers"],
    description="Manually trigger an immediate price check for a tracker.",
)
@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def trigger_check(request, pk):
    """Enqueue an immediate scrape for the given tracker."""
    try:
        tracker = URLTracker.objects.get(id=pk, user=request.user)
    except URLTracker.DoesNotExist:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

    from .tasks import trigger_scrape
    trigger_scrape.delay(str(tracker.id))
    return Response({"detail": "Scrape task enqueued.", "tracker_id": str(tracker.id)})


@extend_schema(tags=["Trackers"])
@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def toggle_pause(request, pk):
    """Pause or resume a tracker."""
    try:
        tracker = URLTracker.objects.get(id=pk, user=request.user)
    except URLTracker.DoesNotExist:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

    if tracker.status == URLTracker.Status.PAUSED:
        tracker.status = URLTracker.Status.ACTIVE
    else:
        tracker.status = URLTracker.Status.PAUSED
    tracker.save(update_fields=["status", "updated_at"])
    return Response({"status": tracker.status})
