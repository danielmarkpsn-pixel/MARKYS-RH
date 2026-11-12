#!/usr/bin/env bash
set -euo pipefail

python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt

# This Render service is TEST ONLY. Stop before migrations if the configured
# database is not the isolated Neon test database.
python - <<'PY'
import os
import sys
from urllib.parse import urlparse

database_url = os.getenv("DATABASE_URL", "")
if not database_url:
    raise SystemExit("DATABASE_URL não configurada; nenhuma migração foi executada.")

parsed = urlparse(database_url)
database_name = parsed.path.lstrip("/")
database_host = parsed.hostname or ""

print(f"Banco de destino verificado: {database_name}")
print(f"Host do banco verificado: {database_host}")

if database_name != "markys_rh_test":
    raise SystemExit(
        "BLOQUEIO DE SEGURANÇA: este serviço aceita somente o banco markys_rh_test."
    )
if not database_host.endswith(".neon.tech"):
    raise SystemExit(
        "BLOQUEIO DE SEGURANÇA: o host não é um endpoint Neon. Nenhuma migração foi executada."
    )
PY

python backend/manage.py migrate --noinput
python backend/manage.py collectstatic --noinput
