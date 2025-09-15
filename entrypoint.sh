#!/bin/sh

# Exit immediately if a command exits with a non-zero status.
set -e

# Default to running the web server if no command is specified
if [ "$1" = "" ]; then
    echo "Starting Gunicorn web server..."
    exec gunicorn -b 0.0.0.0:5000 "run:create_app()"

elif [ "$1" = "worker" ]; then
    echo "Starting Celery worker..."
    exec celery -A celery_worker.celery worker --loglevel=info

else
    # Execute any other command passed to the entrypoint
    exec "$@"
fi
