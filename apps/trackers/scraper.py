"""
scraper.py — fetches a URL and extracts a price from the page.

Strategy:
1. If `price_selector` is set on the tracker, use it directly (CSS selector).
2. Otherwise run auto-detection: look for common e-commerce price patterns.
"""
import re
import logging
import requests
from bs4 import BeautifulSoup
from decimal import Decimal, InvalidOperation

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# Common CSS selectors used by major Indian/global e-commerce sites
AUTO_DETECT_SELECTORS = [
    # Amazon India
    "span.a-price-whole",
    "#priceblock_ourprice",
    "#priceblock_dealprice",
    "span#price_inside_buybox",
    # Flipkart
    "div._30jeq3._16Jk6d",
    "div._30jeq3",
    # Myntra
    "span.pdp-price strong",
    # Generic patterns
    "[itemprop='price']",
    ".price",
    ".product-price",
    "#price",
    "span.price",
]

# Regex to extract numeric price value from raw text like "₹1,23,456.78" or "$1,234"
PRICE_RE = re.compile(r"[\d,]+(?:\.\d{1,2})?")


def _parse_price(raw: str) -> Decimal | None:
    """Extract a Decimal from raw price text. Returns None if parsing fails."""
    raw = raw.strip().replace("\u00a0", " ")
    match = PRICE_RE.search(raw)
    if not match:
        return None
    digits = match.group().replace(",", "")
    try:
        return Decimal(digits)
    except InvalidOperation:
        return None


def scrape_price(url: str, price_selector: str = "") -> dict:
    """
    Fetch `url` and return a dict:
        { "price": Decimal | None, "raw_text": str, "error": str }
    """
    result = {"price": None, "raw_text": "", "error": ""}
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        resp.raise_for_status()
    except requests.RequestException as exc:
        result["error"] = f"HTTP error: {exc}"
        logger.warning("Failed to fetch %s: %s", url, exc)
        return result

    soup = BeautifulSoup(resp.text, "lxml")

    selectors = [price_selector] if price_selector else AUTO_DETECT_SELECTORS
    for selector in selectors:
        try:
            el = soup.select_one(selector)
        except Exception:
            continue
        if el:
            raw = el.get_text(separator=" ").strip()
            price = _parse_price(raw)
            if price is not None:
                result["raw_text"] = raw[:256]
                result["price"] = price
                logger.info("Scraped %s → %s (%s)", url, price, raw[:40])
                return result

    result["error"] = "Could not locate price element on page."
    logger.warning("No price found for %s", url)
    return result
