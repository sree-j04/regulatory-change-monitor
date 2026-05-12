"""
Scrapers for official US financial regulatory sources.
Each scraper pulls the latest updates from RSS feeds or HTML pages.

Sources covered:
  - Federal Reserve (federalreserve.gov)
  - SEC (sec.gov)
  - OCC (occ.gov)
  - FDIC (fdic.gov)
  - CFPB (consumerfinance.gov)
  - FinCEN (fincen.gov)
  - CFTC (cftc.gov)
  - FSOC (home.treasury.gov/policy-issues/financial-markets-financial-institutions-and-fiscal-service/fsoc)
"""

import feedparser
import requests
import re
from datetime import datetime
from typing import Optional
from bs4 import BeautifulSoup
from loguru import logger
from dateutil import parser as dateparser


# ── Shared helpers ───────────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; RegulatoryMonitor/1.0; "
        "+https://github.com/your-org/regulatory-change-monitor)"
    )
}


def _clean(text: Optional[str]) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", BeautifulSoup(text, "html.parser").get_text()).strip()


def _parse_date(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    try:
        return dateparser.parse(raw)
    except Exception:
        return None


def _fetch_rss(url: str) -> list[dict]:
    """Generic RSS/Atom feed fetcher. Returns list of entry dicts."""
    try:
        feed = feedparser.parse(url)
        return feed.entries
    except Exception as e:
        logger.error(f"RSS fetch failed [{url}]: {e}")
        return []


# ── Individual source scrapers ───────────────────────────────────────────────

def scrape_federal_reserve() -> list[dict]:
    """
    Federal Reserve press releases & regulatory notices.
    RSS: https://www.federalreserve.gov/feeds/press_all.xml
    """
    logger.info("Scraping Federal Reserve...")
    entries = _fetch_rss("https://www.federalreserve.gov/feeds/press_all.xml")
    results = []
    for e in entries:
        results.append({
            "source": "Federal Reserve",
            "source_url": e.get("link", ""),
            "title": _clean(e.get("title", "")),
            "summary": _clean(e.get("summary", "")),
            "published_date": _parse_date(e.get("published")),
            "regulation_type": "Prudential / Monetary Policy",
        })
    logger.info(f"  Federal Reserve → {len(results)} items")
    return results


def scrape_sec() -> list[dict]:
    """
    SEC litigation releases, rule-making, and press releases.
    RSS: https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=&dateb=&owner=include&count=40&search_text=&output=atom
    """
    logger.info("Scraping SEC...")
    entries = _fetch_rss(
        "https://www.sec.gov/cgi-bin/browse-edgar"
        "?action=getcurrent&type=&dateb=&owner=include&count=40&output=atom"
    )
    press_entries = _fetch_rss("https://www.sec.gov/rss/news/pressreleases.rss")
    all_entries = entries + press_entries

    results = []
    for e in all_entries:
        results.append({
            "source": "SEC",
            "source_url": e.get("link", ""),
            "title": _clean(e.get("title", "")),
            "summary": _clean(e.get("summary", e.get("description", ""))),
            "published_date": _parse_date(e.get("published", e.get("updated"))),
            "regulation_type": "Securities / Markets",
        })
    logger.info(f"  SEC → {len(results)} items")
    return results


def scrape_occ() -> list[dict]:
    """
    OCC bulletins and interpretive letters.
    RSS: https://www.occ.gov/tools/rss-feeds/occ-rss-feed.xml
    """
    logger.info("Scraping OCC...")
    entries = _fetch_rss("https://www.occ.gov/tools/rss-feeds/occ-rss-feed.xml")
    results = []
    for e in entries:
        results.append({
            "source": "OCC",
            "source_url": e.get("link", ""),
            "title": _clean(e.get("title", "")),
            "summary": _clean(e.get("summary", "")),
            "published_date": _parse_date(e.get("published")),
            "regulation_type": "National Bank / Prudential",
        })
    logger.info(f"  OCC → {len(results)} items")
    return results


def scrape_fdic() -> list[dict]:
    """
    FDIC financial institution letters (FIL) and press releases.
    RSS: https://www.fdic.gov/news/financial-institution-letters/fil-rss.xml
    """
    logger.info("Scraping FDIC...")
    fil_entries  = _fetch_rss("https://www.fdic.gov/news/financial-institution-letters/fil-rss.xml")
    news_entries = _fetch_rss("https://www.fdic.gov/news/press-releases/fdic-press-releases-rss.xml")
    results = []
    for e in fil_entries + news_entries:
        results.append({
            "source": "FDIC",
            "source_url": e.get("link", ""),
            "title": _clean(e.get("title", "")),
            "summary": _clean(e.get("summary", "")),
            "published_date": _parse_date(e.get("published")),
            "regulation_type": "Deposit Insurance / Bank Safety",
        })
    logger.info(f"  FDIC → {len(results)} items")
    return results


def scrape_cfpb() -> list[dict]:
    """
    CFPB newsroom (consumer protection rules).
    RSS: https://www.consumerfinance.gov/about-us/newsroom/feed/
    """
    logger.info("Scraping CFPB...")
    entries = _fetch_rss("https://www.consumerfinance.gov/about-us/newsroom/feed/")
    results = []
    for e in entries:
        results.append({
            "source": "CFPB",
            "source_url": e.get("link", ""),
            "title": _clean(e.get("title", "")),
            "summary": _clean(e.get("summary", "")),
            "published_date": _parse_date(e.get("published")),
            "regulation_type": "Consumer Protection",
        })
    logger.info(f"  CFPB → {len(results)} items")
    return results


def scrape_fincen() -> list[dict]:
    """
    FinCEN news releases (AML/BSA).
    RSS: https://www.fincen.gov/news/news-releases/feed
    """
    logger.info("Scraping FinCEN...")
    entries = _fetch_rss("https://www.fincen.gov/news/news-releases/feed")
    results = []
    for e in entries:
        results.append({
            "source": "FinCEN",
            "source_url": e.get("link", ""),
            "title": _clean(e.get("title", "")),
            "summary": _clean(e.get("summary", "")),
            "published_date": _parse_date(e.get("published")),
            "regulation_type": "AML / BSA / Financial Crime",
        })
    logger.info(f"  FinCEN → {len(results)} items")
    return results


def scrape_cftc() -> list[dict]:
    """
    CFTC press releases (derivatives / futures).
    RSS: https://www.cftc.gov/PressRoom/PressReleases/rss
    """
    logger.info("Scraping CFTC...")
    entries = _fetch_rss("https://www.cftc.gov/PressRoom/PressReleases/rss")
    results = []
    for e in entries:
        results.append({
            "source": "CFTC",
            "source_url": e.get("link", ""),
            "title": _clean(e.get("title", "")),
            "summary": _clean(e.get("summary", "")),
            "published_date": _parse_date(e.get("published")),
            "regulation_type": "Derivatives / Commodities",
        })
    logger.info(f"  CFTC → {len(results)} items")
    return results


# ── Orchestrator ─────────────────────────────────────────────────────────────

def scrape_all() -> list[dict]:
    """Run all scrapers and return a deduplicated flat list."""
    all_items: list[dict] = []

    scrapers = [
        scrape_federal_reserve,
        scrape_sec,
        scrape_occ,
        scrape_fdic,
        scrape_cfpb,
        scrape_fincen,
        scrape_cftc,
    ]

    for fn in scrapers:
        try:
            items = fn()
            all_items.extend(items)
        except Exception as exc:
            logger.error(f"Scraper {fn.__name__} crashed: {exc}")

    # Deduplicate by URL
    seen_urls: set[str] = set()
    deduped = []
    for item in all_items:
        url = item.get("source_url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            deduped.append(item)
        elif not url:
            deduped.append(item)

    logger.info(f"Total scraped (deduped): {len(deduped)}")
    return deduped