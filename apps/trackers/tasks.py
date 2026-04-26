import logging
from decimal import Decimal
from celery import shared_task
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

logger = logging.getLogger(__name__)
channel_layer = get_channel_layer()


def _push_ws(tracker_id: str, payload: dict):
    """Send a message to the WebSocket group for this tracker."""
    group_name = f"tracker_{tracker_id}"
    try:
        async_to_sync(channel_layer.group_send)(
            group_name,
            {"type": "price.update", "data": payload},
        )
    except Exception as exc:
        logger.warning("WS push failed for tracker %s: %s", tracker_id, exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_tracker(self, tracker_id: str):
    """
    Fetch the price for a single URLTracker.
    Saves a PriceHistory row if the price changed, then pushes
    a WebSocket message to any connected clients.
    """
    from apps.trackers.models import URLTracker, PriceHistory

    try:
        tracker = URLTracker.objects.get(id=tracker_id, status__in=["active", "error"])
    except URLTracker.DoesNotExist:
        logger.info("Tracker %s not found or paused — skipping.", tracker_id)
        return

    from apps.trackers.scraper import scrape_price

    result = scrape_price(tracker.url, tracker.price_selector)

    if result["error"]:
        tracker.record_check(price=None, error=result["error"])
        _push_ws(str(tracker.id), {
            "tracker_id": str(tracker.id),
            "event": "error",
            "message": result["error"],
        })
        return

    new_price: Decimal = result["price"]
    old_price: Decimal | None = tracker.last_price

    # Determine if we should record this data point and alert
    price_changed = old_price is None or new_price != old_price
    dropped = old_price is not None and new_price < old_price

    if price_changed:
        PriceHistory.objects.create(
            tracker=tracker,
            price=new_price,
            raw_text=result["raw_text"],
        )

    tracker.record_check(price=float(new_price))

    # Calculate drop percentage for threshold check
    drop_pct = 0.0
    if dropped and old_price:
        drop_pct = float((old_price - new_price) / old_price * 100)

    should_alert = (
        price_changed
        and dropped
        and drop_pct >= float(tracker.alert_threshold_pct)
    ) or (price_changed and float(tracker.alert_threshold_pct) == 0)

    payload = {
        "tracker_id": str(tracker.id),
        "tracker_name": tracker.name,
        "event": "price_update",
        "new_price": str(new_price),
        "old_price": str(old_price) if old_price else None,
        "currency": "INR",
        "drop_pct": round(drop_pct, 2),
        "should_alert": should_alert,
        "raw_text": result["raw_text"],
    }
    _push_ws(str(tracker.id), payload)
    logger.info(
        "Tracker %s: %s → %s (alert=%s)", tracker.name, old_price, new_price, should_alert
    )


@shared_task
def scrape_all_active_trackers():
    """
    Called by Celery Beat periodically.
    Enqueues a scrape_tracker task for every active tracker.
    """
    from apps.trackers.models import URLTracker

    ids = URLTracker.objects.filter(status="active").values_list("id", flat=True)
    count = 0
    for tracker_id in ids:
        scrape_tracker.delay(str(tracker_id))
        count += 1
    logger.info("Enqueued %d scrape tasks.", count)
    return count


@shared_task
def trigger_scrape(tracker_id: str):
    """
    On-demand scrape — called when a user adds or manually refreshes a tracker.
    """
    scrape_tracker.delay(tracker_id)
