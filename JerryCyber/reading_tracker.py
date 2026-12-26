
import sqlite3
import secrets
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from flask import (
    Blueprint, request, render_template_string,
    redirect, url_for, abort
)
from cyber_news import DB_NAME

reading_bp = Blueprint("reading", __name__)
TOKEN = secrets.token_urlsafe(32)
REPORTS = Path(__file__).parent / "reports"

def initialize():
    with closing(sqlite3.connect(DB_NAME)) as c, c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS reading_progress (
                kind TEXT NOT NULL,
                item_key TEXT NOT NULL,
                status TEXT NOT NULL
                    CHECK(status IN (
                        'Unread', 'Viewed', 'Completed'
                    )),
                updated_at TEXT NOT NULL,
                PRIMARY KEY(kind, item_key)
            )
        """)

def get_items():
    initialize()

    with closing(sqlite3.connect(DB_NAME)) as c:
        progress = {
            (kind, key): status
            for kind, key, status in c.execute("""
                SELECT kind, item_key, status
                FROM reading_progress
            """)
        }

        articles = c.execute("""
            SELECT url, title, source
            FROM news_articles
            ORDER BY first_seen DESC
        """).fetchall()

    items = []

    for file in sorted(
        REPORTS.glob("briefing-*.txt"), reverse=True
    ):
        items.append({
            "kind": "report",
            "key": file.name,
            "title": file.stem,
            "source": "JerryCyber",
            "status": progress.get(
                ("report", file.name), "Unread"
            )
        })

    for url, title, source in articles:
        items.append({
            "kind": "article",
            "key": url,
            "title": title,
            "source": source,
            "status": progress.get(
                ("article", url), "Unread"
            )
        })

    return items

@reading_bp.app_context_processor
def reading_context():
    return {"reading_token": TOKEN}

@reading_bp.get("/reading")
def index():
    items = get_items()
    statuses = ["Unread", "Viewed", "Completed"]

    counts = {
        status: sum(
            item["status"] == status for item in items
        )
        for status in statuses
    }

    selected = request.args.get("status", "All")

    filtered = [
        item for item in items
        if selected == "All"
        or item["status"] == selected
    ]

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
    <meta name="viewport"
          content="width=device-width, initial-scale=1">
    <title>JerryCyber Reading Center</title>
    <style>
    body {
        background:#0b1220;
        color:#e2e8f0;
        font-family:Arial,sans-serif;
        padding:20px;
    }
    a,h1 {color:#38bdf8}
    .card {
        background:#122033;
        padding:16px;
        border-radius:12px;
        margin:12px 0;
        overflow-wrap:anywhere;
    }
    button {
        padding:10px;
        margin:4px;
        border:0;
        border-radius:8px;
        background:#38bdf8;
    }
    </style>
    </head>
    <body>
    <a href="/">Back to Dashboard</a>
    <h1>Reading Center</h1>

    {% for status, count in counts.items() %}
    <p><a href="/reading?status={{ status }}">
        {{ status }}: {{ count }}
    </a></p>
    {% endfor %}

    <a href="/reading">Show All</a>

    {% for item in items %}
    <div class="card">
        <small>{{ item.source }}</small>
        <h3>{{ item.title }}</h3>
        <p>Status: {{ item.status }}</p>

        <form action="/reading/change" method="post">
            <input type="hidden" name="token"
                   value="{{ reading_token }}">
            <input type="hidden" name="kind"
                   value="{{ item.kind }}">
            <input type="hidden" name="key"
                   value="{{ item.key }}">

            <button name="action" value="open">
                Open
            </button>
            <button name="action" value="complete">
                Mark Complete
            </button>
            <button name="action" value="reset">
                Mark Unread
            </button>
        </form>
    </div>
    {% endfor %}
    </body>
    </html>
    """, items=filtered, counts=counts)

@reading_bp.post("/reading/change")
def change():
    if request.form.get("token") != TOKEN:
        abort(403)

    kind = request.form.get("kind")
    key = request.form.get("key")
    action = request.form.get("action")

    item = next(
        (i for i in get_items()
         if i["kind"] == kind and i["key"] == key),
        None
    )

    if item is None:
        abort(404)

    destination = None

    if action == "open":
        status = (
            "Completed"
            if item["status"] == "Completed"
            else "Viewed"
        )

        if kind == "article":
            parsed = urlsplit(key)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                abort(400)
            destination = key
        else:
            destination = url_for(
                "reading.document", name=key
            )

    elif action == "complete":
        status = "Completed"
    elif action == "reset":
        status = "Unread"
    else:
        abort(400)

    with closing(sqlite3.connect(DB_NAME)) as c, c:
        c.execute("""
            INSERT INTO reading_progress
            VALUES (?, ?, ?, ?)
            ON CONFLICT(kind, item_key)
            DO UPDATE SET
                status = excluded.status,
                updated_at = excluded.updated_at
        """, (
            kind, key, status,
            datetime.now(timezone.utc).isoformat()
        ))

    return redirect(
        destination or url_for("reading.index"),
        code=303
    )

@reading_bp.get("/reading/document/<name>")
def document(name):
    files = {
        file.name: file
        for file in REPORTS.glob("briefing-*.txt")
    }

    if name not in files:
        abort(404)

    return render_template_string("""
    <meta name="viewport"
          content="width=device-width, initial-scale=1">
    <a href="/reading">Back to Reading Center</a>
    <pre style="white-space:pre-wrap;
                overflow-wrap:anywhere">{{ content }}</pre>
    """, content=files[name].read_text())
