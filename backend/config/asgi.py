"""ASGI entry point for async deployment of the Knowvia Django backend."""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Expose the ASGI application callable for async servers like Uvicorn or Daphne.
application = get_asgi_application()
