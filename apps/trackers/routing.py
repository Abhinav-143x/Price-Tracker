from django.urls import re_path
from .consumers import TrackerConsumer

websocket_urlpatterns = [
    re_path(r"ws/trackers/(?P<tracker_id>[0-9a-f-]+)/$", TrackerConsumer.as_asgi()),
]
