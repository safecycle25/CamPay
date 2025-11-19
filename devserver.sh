#!/bin/bash
source .venv/bin/activate
gunicorn --config gunicorn.conf.py --bind 0.0.0.0:$PORT wsgi:app
