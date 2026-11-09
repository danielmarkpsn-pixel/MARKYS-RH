"""Cloudflare Python Workers entrypoint for the existing Django application.

Django is initialized on the first request, when Worker bindings and secrets
are available. The conventional Django WSGI deployment remains unchanged.
"""
import os
import sys
from pathlib import Path
from urllib.parse import quote

from workers import WorkerEntrypoint, wsgi

BACKEND_DIR = str(Path(__file__).resolve().parent)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

_application = None


def configure_django(worker_env):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    os.environ["DJANGO_SECRET_KEY"] = worker_env.DJANGO_SECRET_KEY
    os.environ["DJANGO_ALLOWED_HOSTS"] = worker_env.DJANGO_ALLOWED_HOSTS
    os.environ["DJANGO_DEBUG"] = "false"

    database = worker_env.HYPERDRIVE
    user = quote(str(database.user), safe="")
    password = quote(str(database.password), safe="")
    name = quote(str(database.database), safe="")
    os.environ["DATABASE_URL"] = (
        f"postgresql://{user}:{password}@{database.host}:{database.port}/{name}?sslmode=disable"
    )

    # Use the pure-Python pg8000 driver in Cloudflare Workers. The ordinary
    # server deployment continues using Django's standard psycopg backend.
    os.environ["DJANGO_DB_ENGINE"] = "django_pg8000"
    os.environ["DJANGO_DB_CONN_MAX_AGE"] = "0"


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        global _application
        if _application is None:
            configure_django(self.env)
            from django.core.wsgi import get_wsgi_application

            _application = get_wsgi_application()
        return await wsgi.fetch(_application, request, self.env)
