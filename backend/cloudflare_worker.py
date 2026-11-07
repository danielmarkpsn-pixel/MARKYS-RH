"""Cloudflare Python Workers entrypoint for the existing Django application.

This file is intentionally separate from config/wsgi.py so conventional
Django deployments remain unchanged.
"""
import os
from urllib.parse import quote

from workers import env, wsgi

# Configure Django before importing the WSGI application.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ["DJANGO_SECRET_KEY"] = env.DJANGO_SECRET_KEY
os.environ["DJANGO_ALLOWED_HOSTS"] = env.DJANGO_ALLOWED_HOSTS
os.environ["DJANGO_DEBUG"] = "false"
# Hyperdrive exposes connection fields to the Worker. Build a PostgreSQL URL
# without placing database credentials in source control or Wrangler vars.
database = env.HYPERDRIVE
user = quote(str(database.user), safe="")
password = quote(str(database.password), safe="")
name = quote(str(database.database), safe="")
os.environ["DATABASE_URL"] = (
    f"postgresql://{user}:{password}@{database.host}:{database.port}/{name}"
)
# Hyperdrive provides connection pooling; avoid holding per-isolate Django
# connections open between requests.
os.environ["DJANGO_DB_CONN_MAX_AGE"] = "0"

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
Default = wsgi.entrypoint(application)
