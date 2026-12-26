import json
import sqlite3
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DB_NAME = Path(__file__).with_name("cyber_intelligence.db")

URL = (
    "https://raw.githubusercontent.com/cisagov/"
    "kev-data/develop/known_exploited_vulnerabilities.json"
)

def collect_vulnerabilities():
    request = urllib.request.Request(
        URL,
        headers={"User-Agent": "JerryCyber/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)

    now = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_NAME) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS vulnerabilities (
                cve_id TEXT PRIMARY KEY,
                vendor TEXT,
                product TEXT,
                title TEXT,
                date_added TEXT,
                recommended_action TEXT,
                first_seen TEXT,
                last_seen TEXT
            )
        """)

        for item in data["vulnerabilities"]:
            connection.execute("""
                INSERT INTO vulnerabilities
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(cve_id) DO UPDATE SET
                    vendor = excluded.vendor,
                    product = excluded.product,
                    title = excluded.title,
                    date_added = excluded.date_added,
                    recommended_action = excluded.recommended_action,
                    last_seen = excluded.last_seen
            """, (
                item["cveID"],
                item["vendorProject"],
                item["product"],
                item["vulnerabilityName"],
                item["dateAdded"],
                item["requiredAction"],
                now,
                now
            ))

        total = connection.execute(
            "SELECT COUNT(*) FROM vulnerabilities"
        ).fetchone()[0]

    print("JerryCyber collection successful.")
    print("Stored vulnerabilities:", total)

if __name__ == "__main__":
    collect_vulnerabilities()
