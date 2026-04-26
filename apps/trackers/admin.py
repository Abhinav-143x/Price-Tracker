from django.contrib import admin
from .models import URLTracker, PriceHistory


@admin.register(URLTracker)
class URLTrackerAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "status", "last_price", "last_checked_at", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "url", "user__username")
    readonly_fields = ("last_checked_at", "last_price", "error_message", "created_at", "updated_at")


@admin.register(PriceHistory)
class PriceHistoryAdmin(admin.ModelAdmin):
    list_display = ("tracker", "price", "currency", "recorded_at")
    list_filter = ("currency",)
    search_fields = ("tracker__name",)
