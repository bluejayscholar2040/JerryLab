import sqlite3
import secrets
import math
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from contextlib import closing
from flask import (
    Blueprint, request, render_template_string,
    redirect, abort, Response
)

BASE = Path(__file__).resolve().parent
DB_NAME = BASE / "market.db"
TOKEN = secrets.token_urlsafe(32)

alerts_bp = Blueprint("alerts", __name__)

def connect():
    c = sqlite3.connect(DB_NAME)
    c.row_factory = sqlite3.Row
    return c

def initialize():
    with closing(connect()) as c, c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS price_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                direction TEXT NOT NULL,
                threshold REAL NOT NULL,
                created_at TEXT NOT NULL,
                triggered_date TEXT,
                triggered_price REAL,
                notified_at TEXT
            )
        """)

def check_alerts(since=None):
    initialize()

    with closing(connect()) as c, c:
        alerts = c.execute("""
            SELECT * FROM price_alerts
            WHERE triggered_date IS NULL
        """).fetchall()

        for alert in alerts:
            latest = c.execute("""
                SELECT trade_date, close, collected_at
                FROM daily_prices
                WHERE symbol = ?
                ORDER BY trade_date DESC
                LIMIT 1
            """, (alert["symbol"],)).fetchone()

            if not latest:
                continue

            if since and latest["collected_at"] < since:
                continue

            price = latest["close"]

            matched = (
                alert["direction"] == "above"
                and price >= alert["threshold"]
            ) or (
                alert["direction"] == "below"
                and price <= alert["threshold"]
            )

            if matched:
                c.execute("""
                    UPDATE price_alerts
                    SET triggered_date = ?,
                        triggered_price = ?
                    WHERE id = ?
                """, (
                    latest["trade_date"],
                    price,
                    alert["id"]
                ))

def send_notification(title, message, notification_id):
    command = shutil.which("termux-notification")

    if not command:
        print("Android notifications unavailable.")
        return False

    try:
        subprocess.run([
            command,
            "--id", str(notification_id),
            "--title", title,
            "--content", message
        ], check=True, timeout=15)

        return True
    except (subprocess.SubprocessError, OSError):
        return False

def notify_alerts():
    initialize()

    with closing(connect()) as c:
        alerts = c.execute("""
            SELECT * FROM price_alerts
            WHERE triggered_date IS NOT NULL
            AND notified_at IS NULL
        """).fetchall()

    for alert in alerts:
        message = (
            f'{alert["symbol"]} closed at '
            f'${alert["triggered_price"]:.2f} '
            f'on {alert["triggered_date"]}'
        )

        if send_notification(
            "JerryMarket Price Alert",
            message,
            73000 + alert["id"]
        ):
            with closing(connect()) as c, c:
                c.execute("""
                    UPDATE price_alerts
                    SET notified_at = ?
                    WHERE id = ?
                """, (
                    datetime.now(timezone.utc).isoformat(),
                    alert["id"]
                ))

@alerts_bp.get("/alerts")
def view_alerts():
    initialize()

    with closing(connect()) as c:
        symbols = c.execute("""
            SELECT DISTINCT symbol
            FROM daily_prices
            ORDER BY symbol
        """).fetchall()

        alerts = c.execute("""
            SELECT * FROM price_alerts
            ORDER BY id DESC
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
    h1,a {color:#4ade80}
    .card {
        background:#122033;
        padding:16px;
        border-radius:12px;
        margin:12px 0;
    }
    input,select,button {
        padding:12px;
        margin:5px;
        border-radius:8px;
        max-width:100%;
        box-sizing:border-box;
    }
    </style>

    <a href="/">Back to Dashboard</a>
    <h1>JerryMarket Price Alerts</h1>

    <div class="card">
    <form action="/alerts/create" method="post">

        <input type="hidden"
               name="token" value="{{ token }}">

        <select name="symbol">
        {% for stock in symbols %}
            <option>{{ stock.symbol }}</option>
        {% endfor %}
        </select>

        <select name="direction">
            <option value="above">At or Above</option>
            <option value="below">At or Below</option>
        </select>

        <input type="number" name="threshold"
               min="0.01" step="0.01"
               placeholder="Target price" required>

        <button>Create Alert</button>
    </form>
    </div>

    {% for alert in alerts %}
    <div class="card">
        <h2>{{ alert.symbol }}</h2>

        <p>Target: {{ alert.direction }}
        ${{ "%.2f"|format(alert.threshold) }}</p>

        {% if alert.triggered_date %}
        <p style="color:#4ade80">
            Triggered: {{ alert.triggered_date }}
            at ${{ "%.2f"|format(alert.triggered_price) }}
        </p>
        {% else %}
        <p style="color:#fbbf24">Monitoring</p>
        {% endif %}

        <form action="/alerts/{{ alert.id }}/delete"
              method="post">

            <input type="hidden"
                   name="token" value="{{ token }}">

            <button>Remove Alert</button>
        </form>
    </div>
    {% else %}
    <p>No alerts created yet.</p>
    {% endfor %}
    """, symbols=symbols, alerts=alerts, token=TOKEN)

@alerts_bp.post("/alerts/create")
def create():
    if request.form.get("token") != TOKEN:
        abort(403)

    symbol = request.form.get("symbol")
    direction = request.form.get("direction")

    try:
        threshold = float(request.form["threshold"])
    except (ValueError, KeyError):
        abort(400)

    if not math.isfinite(threshold) or threshold <= 0:
        abort(400)

    if direction not in ("above", "below"):
        abort(400)

    initialize()

    with closing(connect()) as c, c:
        if not c.execute("""
            SELECT 1 FROM daily_prices
            WHERE symbol = ? LIMIT 1
        """, (symbol,)).fetchone():
            abort(400)

        c.execute("""
            INSERT INTO price_alerts (
                symbol, direction, threshold, created_at
            ) VALUES (?, ?, ?, ?)
        """, (
            symbol, direction, threshold,
            datetime.now(timezone.utc).isoformat()
        ))

    check_alerts()
    return redirect("/alerts")

@alerts_bp.post("/alerts/<int:alert_id>/delete")
def delete(alert_id):
    if request.form.get("token") != TOKEN:
        abort(403)

    with closing(connect()) as c, c:
        c.execute(
            "DELETE FROM price_alerts WHERE id = ?",
            (alert_id,)
        )

    return redirect("/alerts")

@alerts_bp.get("/briefing")
def briefing():
    reports = sorted(
        (BASE / "reports").glob("market-*.txt")
    )

    if not reports:
        return "No market reports available.", 404

    return Response(
        reports[-1].read_text(),
        mimetype="text/plain"
    )
