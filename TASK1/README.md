# Autonomous Web Scraper & Data Extractor

A Python scraper that follows paginated product listings on [books.toscrape.com](https://books.toscrape.com) (a practice site for scraping) and exports the data to CSV and JSON.

## Features
- Follows the "next" link from page to page
- Parses HTML with BeautifulSoup4
- Sends a custom User-Agent header
- Retries temporary failures and handles errors
- Removes duplicates by product URL
- Waits between page requests

## Requirements
- Python 3
- requests
- beautifulsoup4

## Installation
```bash
pip install -r requirements.txt
```

## Usage
```bash
python scraper.py
```

| Option | Default | Description |
|---|---|---|
| `--limit` | 200 | Maximum number of records |
| `--delay` | 0.5 | Seconds between page requests |
| `--out` | books | Output filename without extension |

Example: `python scraper.py --limit 500 --out catalogue`

## Output
The default run saves 200 records to `books.csv` and `books.json`.

| Field | Description |
|---|---|
| `title` | Book title |
| `price_gbp` | Price in British pounds |
| `rating` | Star rating, 1 to 5 |
| `availability` | Stock status |
| `product_url` | Link to the product page |
| `image_url` | Link to the cover image |
| `source_page` | Listing page the record came from |
| `scraped_at` | Time of extraction (UTC) |

## Project Structure
```
├── scraper.py
├── requirements.txt
├── books.csv
├── books.json
└── README.md
```

## Limitations
The page selectors are specific to books.toscrape.com, so other sites need changes. Prices on this practice site are not real.
