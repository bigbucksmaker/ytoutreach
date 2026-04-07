from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

import config

logger = logging.getLogger(__name__)

TOKEN_PATH = "token.json"


def get_credentials() -> Credentials:
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, config.SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                config.GMAIL_CREDENTIALS_PATH, config.SCOPES
            )
            creds = flow.run_local_server(port=8080)
        with open(TOKEN_PATH, "w") as f:
            f.write(creds.to_json())
    return creds


def get_sheets_service():
    return build("sheets", "v4", credentials=get_credentials())


def get_gmail_service():
    return build("gmail", "v1", credentials=get_credentials())


def read_all_rows(service, sheet_name: str) -> list:
    """Read columns A-D only — never touch E, F, G or beyond."""
    sheet_range = "'{name}'!A2:D".format(name=sheet_name)
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=config.GOOGLE_SHEET_ID, range=sheet_range)
        .execute()
    )
    return result.get("values", [])


def pad_row(row: list) -> list:
    return row + [""] * (config.TOTAL_COLUMNS - len(row))


def _col_letter(col_idx: int) -> str:
    return chr(ord("A") + col_idx)


def uncheck_send(service, sheet_name: str, row_index: int):
    """Uncheck the 'First Email' checkbox (column D) after sending."""
    sheet_row = row_index + 2
    cell_range = "'{sheet}'!D{row}".format(sheet=sheet_name, row=sheet_row)
    service.spreadsheets().values().update(
        spreadsheetId=config.GOOGLE_SHEET_ID,
        range=cell_range,
        valueInputOption="USER_ENTERED",
        body={"values": [["FALSE"]]},
    ).execute()


def get_ready_to_send(rows: list) -> list:
    """Find rows where the checkbox is checked and email exists."""
    results = []
    for i, row in enumerate(rows):
        row = pad_row(row)
        send_flag = row[config.COL_SEND].strip().upper()
        email = row[config.COL_EMAIL].strip()
        if send_flag == "TRUE" and email:
            results.append((i, row))
    return results


# ---------------------------------------------------------------------------
# Sent log — local file that tracks every email sent, survives restarts
# ---------------------------------------------------------------------------

def _sent_log_key(sheet_name: str, email: str) -> str:
    """Unique key for a sent email: tab + email address."""
    return "{}|{}".format(sheet_name, email.lower().strip())


def load_sent_log() -> set:
    """Load the set of already-sent keys from disk."""
    if not os.path.exists(config.SENT_LOG_PATH):
        return set()
    with open(config.SENT_LOG_PATH, "r") as f:
        return set(line.strip() for line in f if line.strip())


def record_sent(sheet_name: str, email: str):
    """Append a sent record to the log file."""
    key = _sent_log_key(sheet_name, email)
    with open(config.SENT_LOG_PATH, "a") as f:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        f.write("{} # {}\n".format(key, now))
    logger.info("Recorded sent: %s", key)


def was_already_sent(sent_log: set, sheet_name: str, email: str) -> bool:
    """Check if we've already sent to this email on this tab."""
    key = _sent_log_key(sheet_name, email)
    return key in sent_log
