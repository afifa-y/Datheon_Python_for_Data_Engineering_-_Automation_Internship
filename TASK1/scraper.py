#!/usr/bin/env python3
"""Paginated product scraper for books.toscrape.com -> CSV and JSON."""
import argparse
import csv
import json
import logging
import time
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def make_session():
    session = requests.Session()
    session.headers["User-Agent"] = "StudentScraper/1.0 (educational project)"
    retry = Retry(total=4, backoff_factor=1,
                  status_forcelist=(429, 500, 502, 503, 504))
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def parse_page(html, page_url):
    """Return (records, next_page_url or None)."""
    soup = BeautifulSoup(html, "html.parser")
    records = []
    for card in soup.select("article.product_pod"):
        try:
            link = card.select_one("h3 a")
            price = card.select_one(".price_color").get_text(strip=True)
            stars = card.select_one("p.star-rating")["class"]
            records.append({
                "title": link["title"],
                "price_gbp": float(price.split("£")[-1]),
                "rating": next((RATINGS[c] for c in stars if c in RATINGS), None),
                "availability": card.select_one(".availability").get_text(strip=True),
                "product_url": urljoin(page_url, link["href"]),
                "image_url": urljoin(page_url, card.select_one("img")["src"]),
                "source_page": page_url,
                "scraped_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            })
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            logging.warning("Skipped a malformed card on %s: %r", page_url, exc)
    nxt = soup.select_one("li.next a")
    return records, urljoin(page_url, nxt["href"]) if nxt else None


def scrape(start_url, limit, delay):
    session = make_session()
    url, records, seen = start_url, [], set()
    while url and len(records) < limit:
        try:
            response = session.get(url, timeout=15)
            response.raise_for_status()
        except requests.RequestException as exc:
            logging.error("Stopping: could not fetch %s: %s", url, exc)
            break
        response.encoding = "utf-8"
        found, url = parse_page(response.text, response.url)
        for record in found:
            if record["product_url"] not in seen:
                seen.add(record["product_url"])
                records.append(record)
        logging.info("Collected %d records", len(records))
        if url:
            time.sleep(delay)
    return records[:limit]


def save(records, stem):
    with open(f"{stem}.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    with open(f"{stem}.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--delay", type=float, default=0.5)
    parser.add_argument("--out", default="books")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    records = scrape(START_URL, args.limit, args.delay)
    if not records:
        raise SystemExit("No records collected; nothing saved.")
    save(records, args.out)
    logging.info("Saved %d records to %s.csv and %s.json", len(records), args.out, args.out)


if __name__ == "__main__":
    main()
