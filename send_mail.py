"""Email the RAG RAG answers in the message body.

Needs these environment variables: SMTP_USER, SMTP_PASSWORD, MAIL_TO
"""
import csv
import html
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


def format_html(today):
    """Build a styled version of the results, one card per answer."""
    cards = []
    with RESULTS.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            # Escape the text so it can't be read as HTML
            safe = {key: html.escape(value) for key, value in row.items()}
            answer = safe["answer"].replace("\n", "<br>")
            cards.append(f"""
            <div style="border:1px solid #ddd;border-radius:8px;padding:16px;margin-bottom:16px">
              <h3 style="margin:0 0 8px;color:#1a4d8f">{safe['question']}</h3>
              <p style="margin:0 0 12px;line-height:1.5">{answer}</p>
              <small style="color:#666">{safe['embedding_model']}<br>
              Sources: {safe['sources']}</small>
            </div>""")
    return f"""
    <html><body style="font-family:Arial,sans-serif;color:#222;background:#fff">
      <div style="max-width:640px;margin:auto">
        <h2 style="border-bottom:3px solid #1a4d8f;padding-bottom:8px">
          Daily RAG results - {today}</h2>
        {''.join(cards)}
      </div>
    </body></html>"""


def build_message(sender, recipients):
    """Create the email with today's date and the answers in the body."""
    today = datetime.now(IST).strftime("%d %b %Y")
    message = EmailMessage()
    message["Subject"] = f"Daily RAG results - {today}"
    message["From"] = sender
    message["To"] = recipients  # separate several addresses with commas
    message.set_content(format_results())  # plain-text fallback
    message.add_alternative(format_html(today), subtype="html")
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