#!/bin/bash
source .venv/bin/activate
.venv/bin/celery -A app.celery_app.celery worker --loglevel=info
