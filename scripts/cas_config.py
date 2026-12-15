"""Ajustes de laboratorio para la base local efímera."""
import os
from tests.config import *  # noqa: F403

DATABASES["default"].update(
    NAME="postgres", USER="caslab", HOST="127.0.0.1",
    PORT=os.environ["CAS_PORT"], PASSWORD=os.environ["CAS_DB_KEY"],
    TEST={"NAME": "test_caslab"})
MEDIA_ROOT = os.environ["CAS_MEDIA"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
ENABLE_TELEMETRY = False
CELERY_BROKER_URL = "memory://"
