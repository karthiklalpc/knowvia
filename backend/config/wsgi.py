"""WSGI entry point for deploying the Knowvia Django backend."""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Expose the WSGI application callable for production servers like Gunicorn.
application = get_wsgi_application()
