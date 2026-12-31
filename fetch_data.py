"""Fetch web page text and save it to data/latest.json (overwritten each run)."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from trafilatura import extract, fetch_url

IST = timezone(timedelta(hours=5, minutes=30))

# {year} is replaced with the current year, or last year if that page fails
URLS = [
    "https://goldpriceindia.com/",
    "https://goldpriceindia.com/gold-price-{year}.php",
    "https://goldpriceindia.com/gold-price-bhubaneshwar.php",  # replace with your URLs
]
DATA_FILE = Path("data/latest.json")


def candidate_urls(template):
    """Return the addresses to try for one entry in URLS, best first."""
    if "{year}" not in template:
        return [template]
    year = datetime.now(IST).year
    return [template.format(year=y) for y in (year, year - 1)]


def fetch_documents():
    """Return {url: text} for every page that could be read."""
    doc_dict = {}
    for template in URLS:
        for url in candidate_urls(template):
            downloaded = fetch_url(url)
            text = extract(downloaded) if downloaded else None
            if text:
                doc_dict[url] = text
                print(f"{url}: {len(text)} characters")
                break
            print(f"Could not fetch: {url}")
    return doc_dict


def main():
    """Fetch the pages and save them, stopping the workflow if all fail."""
    documents = fetch_documents()
    if not documents:
        raise SystemExit("No data fetched; keeping the old file.")
    DATA_FILE.parent.mkdir(exist_ok=True)
    DATA_FILE.write_text(
        json.dumps(documents, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()