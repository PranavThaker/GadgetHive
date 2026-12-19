#!/usr/bin/env bash
# Render build step (run from the directory containing manage.py).
set -o errexit
cd "$(dirname "$0")"
pip install -r ../requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
