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


def process_send(sheets_service, gmail_service, sheet_name: str, row_index: int, row: list, sent_log: set):
    """Send the partnership email for a checked row."""
    row = sheet_manager.pad_row(row)

    creator_name = row[config.COL_CREATOR_NAME].strip()
    email = row[config.COL_EMAIL].strip()
    youtube_link = row[config.COL_YOUTUBE_LINK].strip()

    if not email:
        logger.warning("[%s] Row %d has no email, skipping", sheet_name, row_index + 2)
        sheet_manager.uncheck_send(sheets_service, sheet_name, row_index)
        return

    # Double-send protection: check sent log
    if sheet_manager.was_already_sent(sent_log, sheet_name, email):
        logger.warning(
            "[%s] Already sent to %s — skipping (duplicate protection)",
            sheet_name, email,
        )
        sheet_manager.uncheck_send(sheets_service, sheet_name, row_index)
        return

    logger.info(
        "[%s] Sending to row %d: %s (%s) — %s",
        sheet_name, row_index + 2, creator_name, email, youtube_link,
    )

    result = send_email(gmail_service, creator_name, email)

    if result["success"]:
        # Record in sent log FIRST (survives crashes), then uncheck
        sheet_manager.record_sent(sheet_name, email)
        sent_log.add(sheet_manager._sent_log_key(sheet_name, email))
        sheet_manager.uncheck_send(sheets_service, sheet_name, row_index)
        logger.info("Sent successfully to %s", email)
    else:
        sheet_manager.uncheck_send(sheets_service, sheet_name, row_index)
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

    # Load sent log from disk (persists across restarts)
    sent_log = sheet_manager.load_sent_log()
    logger.info("Loaded sent log: %d previous sends recorded", len(sent_log))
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
                        process_send(sheets_service, gmail_service, sheet_name, row_index, row, sent_log)
                        time.sleep(config.SEND_DELAY_SECONDS)
                    except Exception as e:
                        logger.exception("[%s] Error on row %d: %s", sheet_name, row_index + 2, e)

            except Exception as e:
                logger.exception("[%s] Polling error: %s", sheet_name, e)

        time.sleep(config.POLLING_INTERVAL_SECONDS)


if __name__ == "__main__":
    run_polling_loop()
