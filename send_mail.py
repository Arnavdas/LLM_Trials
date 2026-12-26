"""Email the RAG RAG answers in the message body.

Needs these environment variables: SMTP_USER, SMTP_PASSWORD, MAIL_TO
"""
import csv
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


def format_results():
    """Turn the CSV rows into readable text."""
    with RESULTS.open(newline="", encoding="utf-8-sig") as f:
        return "\n\n".join(
            f"Q: {row['question']}\nA: {row['answer']}\nSources: {row['sources']}"
            for row in csv.DictReader(f)
        )


def build_message(sender, recipients):
    """Create the email with today's date and the answers in the body."""
    today = datetime.now(IST).strftime("%d %b %Y")
    message = EmailMessage()
    message["Subject"] = f"Daily RAG results - {today}"
    message["From"] = sender
    message["To"] = recipients  # separate several addresses with commas
    message.set_content(format_results())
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