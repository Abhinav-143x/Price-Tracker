from rest_framework import serializers
from .models import URLTracker, PriceHistory


class PriceHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceHistory
        fields = ("id", "price", "currency", "raw_text", "recorded_at")
        read_only_fields = fields


class URLTrackerSerializer(serializers.ModelSerializer):
    latest_history = serializers.SerializerMethodField()

    class Meta:
        model = URLTracker
        fields = (
            "id", "url", "name", "price_selector", "alert_threshold_pct",
            "check_interval", "status", "last_checked_at", "last_price",
            "error_message", "created_at", "latest_history",
        )
        read_only_fields = (
            "id", "status", "last_checked_at", "last_price",
            "error_message", "created_at", "latest_history",
        )

    def get_latest_history(self, obj):
        entries = obj.history.all()[:5]
        return PriceHistorySerializer(entries, many=True).data

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class URLTrackerListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views — no history."""
    class Meta:
        model = URLTracker
        fields = (
            "id", "url", "name", "status", "last_checked_at",
            "last_price", "check_interval", "created_at",
        )
        read_only_fields = fields
