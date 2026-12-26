# Webpages to text

from trafilatura import fetch_url, extract

URLS = [
"https://goldpriceindia.com/",
"https://goldpriceindia.com/gold-price-2026.php",
"https://goldpriceindia.com/gold-price-bhubaneshwar.php",
]
doc_dict = {}

for url in URLS:
    downloaded = fetch_url(url)
    doc_dict[url] = extract(downloaded)
    print(f'{url} : ',len(doc_dict[url]))