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
    sheet_range = "'{name}'!A2:G".format(name=sheet_name)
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


def update_cells(service, sheet_name: str, row_index: int, updates: dict):
    sheet_row = row_index + 2
    data = []
    for col_idx, value in updates.items():
        col_letter = _col_letter(col_idx)
        cell_range = "'{sheet}'!{col}{row}".format(
            sheet=sheet_name, col=col_letter, row=sheet_row
        )
        data.append({"range": cell_range, "values": [[value]]})
    if data:
        service.spreadsheets().values().batchUpdate(
            spreadsheetId=config.GOOGLE_SHEET_ID,
            body={"valueInputOption": "USER_ENTERED", "data": data},
        ).execute()


def mark_sent(service, sheet_name: str, row_index: int):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    update_cells(service, sheet_name, row_index, {
        config.COL_STATUS: "Sent",
        config.COL_SENT_AT: now,
        config.COL_SEND: "FALSE",
    })


def mark_error(service, sheet_name: str, row_index: int, error_msg: str):
    update_cells(service, sheet_name, row_index, {
        config.COL_STATUS: "Failed",
        config.COL_ERROR: error_msg,
        config.COL_SEND: "FALSE",
    })


def get_ready_to_send(rows: list) -> list:
    """Find rows where the checkbox is checked and not already sent."""
    results = []
    for i, row in enumerate(rows):
        row = pad_row(row)
        send_flag = row[config.COL_SEND].strip().upper()
        status = row[config.COL_STATUS].strip()
        email = row[config.COL_EMAIL].strip()
        if send_flag == "TRUE" and status != "Sent" and email:
            results.append((i, row))
    return results
