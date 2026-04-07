from __future__ import annotations

import base64
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import config

logger = logging.getLogger(__name__)

EMAIL_TEMPLATE = """\
<p>Hi {first_name},</p>

<p>I run a media company producing some of the biggest podcasts + tech companies in the Valley.</p>

<p>We also help launch tech companies + go viral on YouTube &amp; X.</p>

<p>If you're open to it, I'd love to chat about a product demo video or sponsor placements with some of the tech companies we work with on your channel.</p>

<p>If this is of interest, feel free to find some time <a href="https://calendly.com/vihaan-atomikgrowth/15min">here</a> to chat more.</p>

<p>Best,<br>{sender_name}</p>
"""

SUBJECT = "Creator Partnerships | Atomik Growth"


def _get_first_name(full_name: str) -> str:
    """Extract first name from full name."""
    return full_name.strip().split()[0] if full_name.strip() else "there"


def build_email(creator_name: str, to_email: str) -> MIMEMultipart:
    """Build the email message with HTML body."""
    first_name = _get_first_name(creator_name)

    html_body = EMAIL_TEMPLATE.format(
        first_name=first_name,
        sender_name=config.SENDER_NAME,
    )

    msg = MIMEMultipart("alternative")
    msg["From"] = "{} <{}>".format(config.SENDER_NAME, config.SENDER_EMAIL)
    msg["To"] = to_email
    msg["Subject"] = SUBJECT

    # CC
    if config.ALWAYS_CC:
        msg["Cc"] = ", ".join(config.ALWAYS_CC)

    msg.attach(MIMEText(html_body, "html"))
    return msg


def send_email(gmail_service, creator_name: str, to_email: str) -> dict:
    """Send the outreach email. Returns {'success': bool, 'error': str}."""
    try:
        msg = build_email(creator_name, to_email)

        # Build recipient list (To + CC)
        all_recipients = [to_email] + config.ALWAYS_CC

        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        body = {"raw": raw}

        gmail_service.users().messages().send(
            userId="me", body=body
        ).execute()

        logger.info("Email sent to %s (%s)", creator_name, to_email)
        return {"success": True, "error": ""}

    except Exception as e:
        logger.error("Failed to send email to %s: %s", to_email, e)
        return {"success": False, "error": str(e)}
