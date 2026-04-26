import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer

logger = logging.getLogger(__name__)


class TrackerConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for a single URLTracker.

    Connect:  ws://host/ws/trackers/<tracker_id>/
    Messages: JSON objects pushed by the Celery worker via Redis channel layer.
    """

    async def connect(self):
        self.tracker_id = self.scope["url_route"]["kwargs"]["tracker_id"]
        self.group_name = f"tracker_{self.tracker_id}"

        # Optional: verify the user owns this tracker
        user = self.scope.get("user")
        if user and user.is_authenticated:
            # Join channel group
            await self.channel_layer.group_add(self.group_name, self.channel_name)
            await self.accept()
            logger.info("WS connected: user=%s tracker=%s", user.id, self.tracker_id)
        else:
            # Reject unauthenticated WS connections
            await self.close(code=4001)

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
        logger.info("WS disconnected: tracker=%s code=%s", self.tracker_id, close_code)

    async def receive(self, text_data=None, bytes_data=None):
        """Client can send {"action": "ping"} to keep the connection alive."""
        if text_data:
            try:
                msg = json.loads(text_data)
                if msg.get("action") == "ping":
                    await self.send(json.dumps({"type": "pong"}))
            except json.JSONDecodeError:
                pass

    # ── Channel layer handler ─────────────────────────────────────────────────
    async def price_update(self, event):
        """
        Called when the Celery worker sends {"type": "price.update", "data": {...}}.
        Forwards the payload to the connected WebSocket client.
        """
        await self.send(text_data=json.dumps({
            "type": "price_update",
            **event["data"],
        }))
