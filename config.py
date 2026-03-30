import os
from pathlib import Path

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load .env file if it exists
env_file = Path(BASE_DIR) / ".env"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

# Gmail API
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
CREDENTIALS_FILE = os.path.join(BASE_DIR, "credentials.json")
TOKEN_FILE = os.path.join(BASE_DIR, "token.json")

# Database
DB_PATH = os.path.join(BASE_DIR, "emails.db")

# Claude API
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLASSIFIER_MODEL = "claude-haiku-4-5-20251001"

# Outreach categories
OUTREACH_TYPES = [
    "sales",
    "partnership",
    "hiring/recruiting",
    "networking",
    "investor",
    "press/media",
    "follow-up",
    "other",
]

# Sync settings
DEFAULT_SYNC_DAYS = 90  # How far back to look on first sync
MAX_EMAILS_PER_SYNC = 500
