from django.apps import AppConfig


class TrackersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.trackers"
    label = "trackers"

    def ready(self):
        # Register the periodic task with Celery Beat on startup
        from django.conf import settings
        self._setup_periodic_tasks(settings.DEFAULT_SCRAPE_INTERVAL)

    def _setup_periodic_tasks(self, interval: int):
        try:
            from django_celery_beat.models import PeriodicTask, IntervalSchedule
            schedule, _ = IntervalSchedule.objects.get_or_create(
                every=interval,
                period=IntervalSchedule.SECONDS,
            )
            PeriodicTask.objects.get_or_create(
                name="scrape-all-active-trackers",
                defaults={
                    "interval": schedule,
                    "task": "apps.trackers.tasks.scrape_all_active_trackers",
                },
            )
        except Exception:
            pass  # DB not ready yet (e.g. first migration run)
