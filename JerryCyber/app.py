import sqlite3
from pathlib import Path
from contextlib import closing
from flask import Flask, render_template
from cyber_news import DB_NAME

app = Flask(__name__)

@app.route("/")
def dashboard():
    with closing(sqlite3.connect(DB_NAME)) as connection:
        connection.row_factory = sqlite3.Row

        vulnerability_count = connection.execute(
            "SELECT COUNT(*) FROM vulnerabilities"
        ).fetchone()[0]

        news_count = connection.execute(
            "SELECT COUNT(*) FROM news_articles"
        ).fetchone()[0]

        vulnerabilities = connection.execute("""
            SELECT * FROM vulnerabilities
            ORDER BY date_added DESC, cve_id DESC
            LIMIT 8
        """).fetchall()

        articles = connection.execute("""
            SELECT * FROM news_articles
            ORDER BY first_seen DESC
            LIMIT 12
        """).fetchall()

    return render_template(
        "dashboard.html",
        vulnerability_count=vulnerability_count,
        news_count=news_count,
        vulnerabilities=vulnerabilities,
        articles=articles
    )


from flask import Response

@app.get("/briefing")
def briefing():
    reports = sorted(
        (Path(__file__).parent / "reports").glob("briefing-*.txt")
    )

    if not reports:
        return "No intelligence reports available.", 404

    content = reports[-1].read_text(encoding="utf-8")

    return Response(
        content,
        mimetype="text/plain"
    )

from flask import request

@app.get("/search")
def search():
    keyword = request.args.get("q", "").strip()
    results = []

    if keyword:
        pattern = f"%{keyword}%"

        with closing(sqlite3.connect(DB_NAME)) as connection:
            connection.row_factory = sqlite3.Row

            results = connection.execute("""
                SELECT * FROM vulnerabilities
                WHERE cve_id LIKE ?
                OR vendor LIKE ?
                OR product LIKE ?
                OR title LIKE ?
                ORDER BY date_added DESC
                LIMIT 50
            """, (
                pattern, pattern, pattern, pattern
            )).fetchall()

    return render_template(
        "search.html",
        keyword=keyword,
        results=results
    )

from analytics import analytics_bp
app.register_blueprint(analytics_bp)

from reading_tracker import reading_bp
app.register_blueprint(reading_bp)
