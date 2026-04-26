import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class URLTracker(models.Model):
    """A URL the user wants to monitor for price changes."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        ERROR = "error", "Error"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="trackers")
    url = models.URLField(max_length=2048)
    name = models.CharField(max_length=255, help_text="Friendly label, e.g. 'RTX 4090 on Amazon'")

    # CSS selector or XPath to locate the price element on the page
    price_selector = models.CharField(
        max_length=512,
        default="",
        blank=True,
        help_text="CSS selector to extract price. Leave blank for auto-detection.",
    )

    # Threshold: alert only if price drops by at least this % (0 = any change)
    alert_threshold_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="Alert when price drops by this % or more. 0 = any change."
    )

    # How often to check (seconds). Default pulled from settings.
    check_interval = models.PositiveIntegerField(default=300)

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    last_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    error_message = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "trackers"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.url[:60]})"

    def record_check(self, price: float | None, error: str = ""):
        """Update tracker state after a scrape attempt."""
        self.last_checked_at = timezone.now()
        if error:
            self.status = self.Status.ERROR
            self.error_message = error
        else:
            self.status = self.Status.ACTIVE
            self.error_message = ""
            if price is not None:
                self.last_price = price
        self.save(update_fields=["last_checked_at", "status", "last_price", "error_message", "updated_at"])


class PriceHistory(models.Model):
    """One data point in the price history of a tracked URL."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tracker = models.ForeignKey(URLTracker, on_delete=models.CASCADE, related_name="history")
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=8, default="INR")
    raw_text = models.CharField(max_length=256, blank=True, help_text="Original scraped text before parsing")
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "price_history"
        ordering = ["-recorded_at"]
        indexes = [
            models.Index(fields=["tracker", "-recorded_at"]),
        ]

    def __str__(self):
        return f"{self.tracker.name}: {self.price} at {self.recorded_at:%Y-%m-%d %H:%M}"
