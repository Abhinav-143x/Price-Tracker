#!/bin/bash
set -e
echo "Running migrations..."
docker compose exec api python manage.py migrate

echo "Creating Celery Beat periodic task..."
docker compose exec api python manage.py shell -c "
from apps.trackers.apps import TrackersConfig
TrackersConfig._setup_periodic_tasks(None, 300)
print('Periodic task ready.')
"

echo ""
echo "Done! Open:"
echo "  Swagger UI   → http://localhost:8000/api/docs/"
echo "  Admin        → http://localhost:8000/admin/"
echo "  WS demo      → open templates/trackers/demo.html in your browser"
echo ""
echo "Create a superuser:"
echo "  docker compose exec api python manage.py createsuperuser"
