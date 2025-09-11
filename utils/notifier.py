# utils/notifier.py
# ----------------------------------
"""
Notifier utility for the project.
Provides a centralized way to send notifications via email, logs, or future integrations.
"""

from utils.logger import get_logger
from typing import List, Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

logger = get_logger(__name__)

# -----------------------------
# Configuration
# -----------------------------
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
EMAIL_USERNAME = os.getenv("EMAIL_USERNAME", "your_email@gmail.com")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "your_password")  # use env variable for security
FROM_NAME = os.getenv("FROM_NAME", "School Scheduler")

# -----------------------------
# Email Notification
# -----------------------------
def send_email(
    to_emails: List[str],
    subject: str,
    body: str,
    html: Optional[str] = None
) -> bool:
    """
    Send an email notification.

    Args:
        to_emails (List[str]): list of recipient emails
        subject (str): email subject
        body (str): plain text body
        html (str, optional): HTML content for the email

    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        # Prepare message
        msg = MIMEMultipart("alternative")
        msg["From"] = f"{FROM_NAME} <{EMAIL_USERNAME}>"
        msg["To"] = ", ".join(to_emails)
        msg["Subject"] = subject

        # Attach plain text and HTML
        msg.attach(MIMEText(body, "plain"))
        if html:
            msg.attach(MIMEText(html, "html"))

        # Send email
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
            server.starttls()
            server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
            server.sendmail(EMAIL_USERNAME, to_emails, msg.as_string())

        logger.info(f"Email sent successfully to {to_emails}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_emails}: {e}")
        return False

# -----------------------------
# Generic Notification (placeholder)
# -----------------------------
def send_notification(message: str, recipients: Optional[List[str]] = None):
    """
    Placeholder for sending notifications via other channels (e.g., SMS, Slack).
    Currently logs the message and optionally sends email if recipients are provided.
    """
    logger.info(f"Notification: {message}")
    if recipients:
        send_email(to_emails=recipients, subject="Notification", body=message)

