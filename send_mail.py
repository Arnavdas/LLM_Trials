"""Email the RAG results CSV as an attachment.

Needs these environment variables: SMTP_USER, SMTP_PASSWORD, MAIL_TO
"""
import os
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path

RESULTS = Path("rag_results.csv")
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
IST = timezone(timedelta(hours=5, minutes=30))


def build_message(sender, recipients):
    """Create the email with today's date and the CSV attached."""
    today = datetime.now(IST).strftime("%d %b %Y")
    message = EmailMessage()
    message["Subject"] = f"Daily RAG results - {today}"
    message["From"] = sender
    message["To"] = recipients  # separate several addresses with commas
    message.set_content("Today's RAG results are attached.")
    message.add_attachment(
        RESULTS.read_bytes(), maintype="text", subtype="csv", filename=RESULTS.name
    )
    return message


def main():
    """Read the settings, then send the email over an encrypted connection."""
    user = os.environ["SMTP_USER"]
    password = os.environ["SMTP_PASSWORD"]
    message = build_message(user, os.environ["MAIL_TO"])

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context, timeout=60) as smtp:
        smtp.login(user, password)
        smtp.send_message(message)
    print("Email sent.")


if __name__ == "__main__":
    main()