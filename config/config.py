import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

TWITCH_APP_ID = os.getenv("TWITCH_APPID")
TWITCH_APP_SECRET = os.getenv("TWITCH_APPSECRET")
TARGET_CHANNEL = os.getenv("TARGET_CHANNEL")
SUPERADMIN_ID = int(os.getenv("TWITCHSUPERADMINID", "0"))

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_DATABASE = os.getenv("DB_DATABASE")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))

WEBSOCKET_DISABLED = os.getenv("WORMINATOR_WS_DISABLED", "").strip().lower() == "true"
