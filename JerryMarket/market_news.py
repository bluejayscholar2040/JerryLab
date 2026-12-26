
import sqlite3
import urllib.request
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlsplit
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing
from flask import Blueprint, render_template_string

BASE = Path(__file__).resolve().parent
DB_NAME = BASE / "market.db"

news_bp = Blueprint("news", __name__)

FEEDS = {
    "Federal Reserve":
        "https://www.federalreserve.gov/feeds/press_monetary.xml",
    "SEC":
        "https://www.sec.gov/news/pressreleases.rss",
    "Bureau of Labor Statistics":
        "https://www.bls.gov/feed/bls_latest.rss"
}

def initialize():
    with closing(sqlite3.connect(DB_NAME)) as c, c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS market_news (
                url TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                published_at TEXT,
                collected_at TEXT NOT NULL
            )
        """)

def collect_news():
    initialize()

    for source, url in FEEDS.items():
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "JerryMarket RSS Reader"}
            )

            with urllib.request.urlopen(
                request, timeout=30
            ) as response:
                root = ET.fromstring(response.read())

            with closing(sqlite3.connect(DB_NAME)) as c, c:
                count = 0

                for item in root.findall(".//{*}item"):
                    title = item.findtext("{*}title")
                    link = item.findtext("{*}link")

                    if not title or not link:
                        continue

                    link = urljoin(url, link)

                    if urlsplit(link).scheme not in (
                        "http", "https"
                    ):
                        continue

                    result = c.execute("""
                        INSERT OR IGNORE INTO market_news
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        link,
                        source,
                        title,
                        item.findtext("{*}pubDate"),
                        datetime.now(timezone.utc).isoformat()
                    ))

                    count += result.rowcount

                print(source, count, "new articles")

        except Exception as error:
            print(source, type(error).__name__)

@news_bp.get("/news")
def news():
    initialize()

    with closing(sqlite3.connect(DB_NAME)) as c:
        c.row_factory = sqlite3.Row

        articles = c.execute("""
            SELECT * FROM market_news
            ORDER BY collected_at DESC
            LIMIT 60
        """).fetchall()

    return render_template_string("""
    <meta name="viewport"
          content="width=device-width, initial-scale=1">

    <style>
    body {
        background:#0b1220;
        color:#e2e8f0;
        font-family:Arial;
        padding:20px;
    }
    a,h1 {color:#4ade80}
    .card {
        background:#122033;
        padding:16px;
        margin:12px 0;
        border-radius:12px;
    }
    </style>

    <a href="/">Back to Dashboard</a>
    <h1>JerryMarket Economic News</h1>

    {% for article in articles %}
    <div class="card">
        <small>{{ article.source }}</small>
        <h3>{{ article.title }}</h3>
        <a href="{{ article.url }}">Read Article</a>
    </div>
    {% else %}
    <p>No articles collected yet.</p>
    {% endfor %}
    """, articles=articles)

if __name__ == "__main__":
    collect_news()
