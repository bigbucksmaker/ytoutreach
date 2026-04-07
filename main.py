#!/usr/bin/env python3
"""
Atomik Growth — YouTube Creator Outreach
Polls a Google Sheet and sends partnership emails when the checkbox is checked.
"""
from __future__ import annotations

import logging
import sys
import time

import config
import sheet_manager
from email_sender import send_email

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def process_send(sheets_service, gmail_service, sheet_name: str, row_index: int, row: list):
    """Send the partnership email for a checked row."""
    row = sheet_manager.pad_row(row)

    creator_name = row[config.COL_CREATOR_NAME].strip()
    email = row[config.COL_EMAIL].strip()
    youtube_link = row[config.COL_YOUTUBE_LINK].strip()

    if not email:
        sheet_manager.mark_error(sheets_service, sheet_name, row_index, "No email address")
        return

    logger.info(
        "[%s] Sending to row %d: %s (%s) — %s",
        sheet_name, row_index + 2, creator_name, email, youtube_link,
    )

    result = send_email(gmail_service, creator_name, email)

    if result["success"]:
        sheet_manager.mark_sent(sheets_service, sheet_name, row_index)
        logger.info("Sent successfully to %s", email)
    else:
        sheet_manager.mark_error(sheets_service, sheet_name, row_index, result["error"])
        logger.error("Send failed for %s: %s", email, result["error"])


def run_polling_loop():
    """Main polling loop."""
    logger.info("Starting YouTube Creator Outreach")
    logger.info("Polling interval: %d seconds", config.POLLING_INTERVAL_SECONDS)
    logger.info("Sender: %s <%s>", config.SENDER_NAME, config.SENDER_EMAIL)
    logger.info("CC: %s", ", ".join(config.ALWAYS_CC))

    # Validate config
    missing = []
    if not config.GOOGLE_SHEET_ID:
        missing.append("GOOGLE_SHEET_ID")
    if not config.SENDER_EMAIL:
        missing.append("SENDER_EMAIL")
    if missing:
        logger.error("Missing config: %s", ", ".join(missing))
        sys.exit(1)

    sheets_service = sheet_manager.get_sheets_service()
    gmail_service = sheet_manager.get_gmail_service()

    logger.info("Authenticated. Watching spreadsheet...")

    while True:
        for sheet_name in config.SHEET_NAMES:
            try:
                rows = sheet_manager.read_all_rows(sheets_service, sheet_name)

                ready = sheet_manager.get_ready_to_send(rows)
                if ready:
                    logger.info("[%s] Found %d row(s) to send", sheet_name, len(ready))

                for row_index, row in ready:
                    try:
                        process_send(sheets_service, gmail_service, sheet_name, row_index, row)
                        time.sleep(config.SEND_DELAY_SECONDS)
                    except Exception as e:
                        logger.exception("[%s] Error on row %d: %s", sheet_name, row_index + 2, e)
                        sheet_manager.mark_error(sheets_service, sheet_name, row_index, str(e))

            except Exception as e:
                logger.exception("[%s] Polling error: %s", sheet_name, e)

        time.sleep(config.POLLING_INTERVAL_SECONDS)


if __name__ == "__main__":
    run_polling_loop()
