import sqlite3
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from cyber_news import DB_NAME

FEEDS = {
    "Krebs on Security": "https://krebsonsecurity.com/feed/",
    "The Hacker News": "https://feeds.feedburner.com/TheHackersNews",
    "SANS ISC": "https://isc.sans.edu/rssfeed.xml"
}

def collect_news():
    with sqlite3.connect(DB_NAME) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS news_articles (
                url TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                published_at TEXT,
                first_seen TEXT NOT NULL
            )
        """)

        for source, url in FEEDS.items():
            try:
                request = urllib.request.Request(
                    url,
                    headers={"User-Agent": "JerryCyber/1.0"}
                )

                with urllib.request.urlopen(
                    request, timeout=30
                ) as response:
                    root = ET.fromstring(response.read())

                count = 0

                for item in root.findall(".//item"):
                    title = item.findtext("title")
                    link = item.findtext("link")
                    published = item.findtext("pubDate")

                    if not title or not link:
                        continue

                    cursor = connection.execute("""
                        INSERT OR IGNORE INTO news_articles
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        link,
                        source,
                        title,
                        published,
                        datetime.now(timezone.utc).isoformat()
                    ))

                    count += cursor.rowcount

                print(f"{source}: {count} new articles")

            except Exception as error:
                print(f"{source}: {error}")

        total = connection.execute(
            "SELECT COUNT(*) FROM news_articles"
        ).fetchone()[0]

        print("Total stored articles:", total)

if __name__ == "__main__":
    collect_news()
