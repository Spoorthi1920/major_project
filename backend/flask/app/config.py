"""Flask configuration for GaiaGuard Telangana (loads from environment)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/flask/.env before reading os.environ
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class Config:
    """Application configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-change-in-production")
    # Admin-only API: set ADMIN_API_TOKEN in production
    ADMIN_API_TOKEN = os.environ.get("ADMIN_API_TOKEN", "dev-admin-token")

    # Telangana bounds (India) — reject analysis outside this box
    TELANGANA_MIN_LAT = float(os.environ.get("TELANGANA_MIN_LAT", "15.8"))
    TELANGANA_MAX_LAT = float(os.environ.get("TELANGANA_MAX_LAT", "19.9"))
    TELANGANA_MIN_LON = float(os.environ.get("TELANGANA_MIN_LON", "77.0"))
    TELANGANA_MAX_LON = float(os.environ.get("TELANGANA_MAX_LON", "81.5"))

    # Google Earth Engine
    GEE_ENABLED = os.environ.get("GEE_ENABLED", "false").lower() in ("1", "true", "yes")
    GEE_PROJECT = os.environ.get("GEE_PROJECT", "")
    GEE_CREDENTIALS_JSON = os.environ.get("GEE_CREDENTIALS_JSON", "")

    # Sentinel-2
    GEE_S2_COLLECTION = os.environ.get("GEE_S2_COLLECTION", "COPERNICUS/S2_SR_HARMONIZED")

    # NDVI rules (spec): forest mask > 0.5; loss if NDVI drop exceeds threshold
    FOREST_NDVI_MIN = float(os.environ.get("FOREST_NDVI_MIN", "0.5"))
    NDVI_DROP_THRESHOLD_NORMAL = float(os.environ.get("NDVI_DROP_THRESHOLD_NORMAL", "-0.25"))
    NDVI_DROP_THRESHOLD_MONSOON = float(os.environ.get("NDVI_DROP_THRESHOLD_MONSOON", "-0.15"))
    # Monsoon months (1–12): June–September
    MONSOON_MONTHS = {6, 7, 8, 9}

    # Max length of period 1 only (p1_start .. p1_end, days inclusive)
    MAX_PERIOD_DAYS = int(os.environ.get("MAX_PERIOD_DAYS", "3"))

    # Status bands by forest loss % (within forest mask)
    STATUS_MODERATE_MIN_PCT = float(os.environ.get("STATUS_MODERATE_MIN_PCT", "2.0"))
    STATUS_CRITICAL_MIN_PCT = float(os.environ.get("STATUS_CRITICAL_MIN_PCT", "10.0"))

    # SQLite for contacts
    BASE_DIR = Path(__file__).resolve().parent.parent
    DATABASE_PATH = os.environ.get(
        "FLASK_CONTACTS_DB",
        str(BASE_DIR / "data" / "contacts.db"),
    )

    # Twilio (optional)
    TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
    TWILIO_FROM_NUMBER = os.environ.get("TWILIO_FROM_NUMBER", "")
    # Global simulation: when true, SMS is logged only (unless overridden)
    SIMULATE_SMS = os.environ.get("SIMULATE_SMS", "true").lower() in ("1", "true", "yes")

    # Flask-Mail
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "localhost")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "true").lower() in ("1", "true", "yes")
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "noreply@gaiaguard.local")

    # Alert simulation: if true, email is also logged only (no SMTP send)
    SIMULATE_EMAIL = os.environ.get("SIMULATE_EMAIL", "true").lower() in ("1", "true", "yes")
