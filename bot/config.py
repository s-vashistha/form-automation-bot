import os

BASE_URL = os.environ.get("TARGET_BASE_URL", "http://localhost:6003")
USERNAME = os.environ.get("BOT_USERNAME", "demo_user")
PASSWORD = os.environ.get("BOT_PASSWORD", "demo_pass123")
HEADLESS = os.environ.get("HEADLESS", "true").lower() == "true"
IMPLICIT_WAIT_SECONDS = 10
EXPLICIT_WAIT_SECONDS = 15
