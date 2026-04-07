import os
from dotenv import load_dotenv

load_dotenv(override=True)

# Google
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
GMAIL_CREDENTIALS_PATH = os.getenv("GMAIL_CREDENTIALS_PATH", "credentials.json")

# Sender
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "")
SENDER_NAME = os.getenv("SENDER_NAME", "")

# CC recipients on every outreach email
ALWAYS_CC = [
    "hannaan@atomikgrowth.com",
    "vihaan@atomikgrowth.com",
    "aviral@atomikgrowth.com",
]

# Polling
POLLING_INTERVAL_SECONDS = int(os.getenv("POLLING_INTERVAL_SECONDS", "15"))
SEND_DELAY_SECONDS = int(os.getenv("SEND_DELAY_SECONDS", "3"))

# ---------------------------------------------------------------------------
# Sheet column indices (0-based)
# ---------------------------------------------------------------------------
COL_YOUTUBE_LINK = 0    # A: YouTube channel link / Channel Name
COL_CREATOR_NAME = 1    # B: Name of creator
COL_EMAIL = 2           # C: Creator/POC email
COL_SEND = 3            # D: "First Email" checkbox

TOTAL_COLUMNS = 4       # Only read/write columns A-D — don't touch E, F, G+

# Local sent log to prevent double-emailing across restarts
SENT_LOG_PATH = "sent_log.txt"

# Sheet tabs to watch
SHEET_NAMES = [
    "AI Dev Tools/Cybersecurity/InfoSec",
    "Accounting/ERPs",
    "Consumer Health",
    "SaaS for SMBs",
]

# Google API scopes
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/gmail.send",
]
