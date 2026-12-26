
import sqlite3
from contextlib import closing
from flask import Blueprint, render_template_string
from cyber_news import DB_NAME

analytics_bp = Blueprint("analytics", __name__)

@analytics_bp.get("/analytics")
def analytics():
    with closing(sqlite3.connect(DB_NAME)) as connection:

        vendors = connection.execute("""
            SELECT COALESCE(vendor, 'Unknown'), COUNT(*)
            FROM vulnerabilities
            GROUP BY 1
            ORDER BY 2 DESC
            LIMIT 10
        """).fetchall()

        trends = connection.execute("""
            SELECT date_added, COUNT(*)
            FROM vulnerabilities
            WHERE date_added >= date('now', '-29 days')
            GROUP BY date_added
            ORDER BY date_added
        """).fetchall()

        sources = connection.execute("""
            SELECT source, COUNT(*)
            FROM news_articles
            GROUP BY source
            ORDER BY 2 DESC
        """).fetchall()

        total = connection.execute(
            "SELECT COUNT(*) FROM vulnerabilities"
        ).fetchone()[0]

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
    <meta name="viewport"
          content="width=device-width, initial-scale=1">
    <title>JerryCyber Analytics</title>
    <style>
    body {
        background: #0b1220;
        color: #e2e8f0;
        font-family: Arial, sans-serif;
        padding: 20px;
    }
    main {
        max-width: 900px;
        margin: auto;
    }
    h1, a {
        color: #38bdf8;
    }
    .card {
        background: #122033;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .track {
        background: #26384d;
        border-radius: 6px;
        height: 16px;
        margin-bottom: 15px;
    }
    .bar {
        background: #38bdf8;
        height: 16px;
        border-radius: 6px;
    }
    </style>
    </head>
    <body>
    <main>
    <a href="/">Back to Dashboard</a>
    <h1>JerryCyber Analytics</h1>

    <div class="card">
        <h2>{{ total }} Known Exploited Vulnerabilities</h2>
    </div>

    {% for heading, rows in groups %}
    <div class="card">
        <h2>{{ heading }}</h2>

        {% if rows %}
            {% set peak = rows|map(attribute=1)|max %}

            {% for label, count in rows %}
            <p>{{ label }}: {{ count }}</p>
            <div class="track">
                <div class="bar"
                     style="width:{{ count / peak * 100 }}%">
                </div>
            </div>
            {% endfor %}
        {% else %}
            <p>No data available.</p>
        {% endif %}
    </div>
    {% endfor %}

    </main>
    </body>
    </html>
    """, total=total, groups=[
        ("Top 10 Vendors", vendors),
        ("Catalog Additions - Last 30 Days", trends),
        ("News Articles by Source", sources)
    ])
