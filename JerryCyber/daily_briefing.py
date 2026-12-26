import sqlite3
from datetime import datetime
from pathlib import Path
from cyber_news import DB_NAME

def generate_report():
    now = datetime.now()

    with sqlite3.connect(DB_NAME) as connection:
        vulnerability_count = connection.execute(
            "SELECT COUNT(*) FROM vulnerabilities"
        ).fetchone()[0]

        news_count = connection.execute(
            "SELECT COUNT(*) FROM news_articles"
        ).fetchone()[0]

        vulnerabilities = connection.execute("""
            SELECT cve_id, vendor, title, recommended_action
            FROM vulnerabilities
            ORDER BY date_added DESC, cve_id DESC
            LIMIT 5
        """).fetchall()

        articles = connection.execute("""
            SELECT source, title, url
            FROM news_articles
            ORDER BY first_seen DESC
            LIMIT 10
        """).fetchall()

    lines = [
        "=" * 50,
        "JERRYCYBER DAILY INTELLIGENCE BRIEFING",
        "=" * 50,
        f"Generated: {now.isoformat()}",
        f"Stored vulnerabilities: {vulnerability_count}",
        f"Stored news articles: {news_count}",
        "",
        "LATEST KNOWN EXPLOITED VULNERABILITIES",
        "-" * 50
    ]

    for cve, vendor, title, action in vulnerabilities:
        lines.extend([
            f"CVE: {cve}",
            f"Vendor: {vendor}",
            f"Vulnerability: {title}",
            f"Recommended action: {action}",
            "-" * 50
        ])

    lines.append("\nRECENTLY COLLECTED NEWS")
    lines.append("-" * 50)

    for source, title, url in articles:
        lines.extend([
            f"Source: {source}",
            f"Headline: {title}",
            f"Link: {url}",
            "-" * 50
        ])

    report = "\n".join(lines)

    directory = Path(__file__).parent / "reports"
    directory.mkdir(exist_ok=True)

    filename = directory / f"briefing-{now:%Y-%m-%d}.txt"
    filename.write_text(report, encoding="utf-8")

    print(report)
    print(f"\nReport saved: {filename}")

if __name__ == "__main__":
    generate_report()
