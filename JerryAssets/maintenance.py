import sqlite3
import secrets
from datetime import date, timedelta
from flask import (
    Blueprint, current_app, render_template,
    request, redirect, url_for, session, abort, flash
)

bp = Blueprint("maintenance", __name__)

EVENTS = (
    "Inspection",
    "Repair",
    "Preventive Maintenance",
    "Software Update",
    "Replacement",
    "Other"
)

def initialize(database):
    with sqlite3.connect(database) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS maintenance_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id INTEGER NOT NULL,
                event_date TEXT NOT NULL,
                action TEXT NOT NULL,
                technician TEXT,
                notes TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(asset_id) REFERENCES assets(id)
            )
        """)

def connect():
    conn = sqlite3.connect(current_app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def warranty_status(value):
    if not value:
        return "Not recorded"

    try:
        expiration = date.fromisoformat(value)
    except ValueError:
        return "Invalid date"

    today = date.today()

    if expiration < today:
        return "Expired"

    if expiration <= today + timedelta(days=30):
        return "Expiring soon"

    return "Active"

@bp.get("/maintenance")
def index():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(32)

    with connect() as conn:
        assets = [
            dict(row) for row in conn.execute(
                "SELECT * FROM assets ORDER BY asset_tag"
            )
        ]

        history = conn.execute("""
            SELECT m.*, a.asset_tag, a.model
            FROM maintenance_history m
            JOIN assets a ON a.id = m.asset_id
            ORDER BY m.event_date DESC, m.id DESC
        """).fetchall()

    for asset in assets:
        asset["warranty_status"] = warranty_status(
            asset["warranty_expiration"]
        )

    return render_template(
        "maintenance.html",
        assets=assets,
        history=history,
        today=date.today().isoformat(),
        events=EVENTS
    )

@bp.post("/maintenance/add")
def add():
    token = request.form.get("csrf", "")

    if not session.get("csrf") or not secrets.compare_digest(
        token, session["csrf"]
    ):
        abort(400)

    asset_id = request.form.get("asset_id", type=int)
    event_date = request.form.get("event_date", "")
    action = request.form.get("action", "")
    technician = request.form.get("technician", "").strip()
    notes = request.form.get("notes", "").strip()

    try:
        date.fromisoformat(event_date)
    except ValueError:
        abort(400)

    if (
        not asset_id or action not in EVENTS
        or not notes or len(notes) > 4000
        or len(technician) > 250
    ):
        abort(400)

    with connect() as conn:
        asset = conn.execute(
            "SELECT id FROM assets WHERE id = ?",
            (asset_id,)
        ).fetchone()

        if asset is None:
            abort(404)

        conn.execute("""
            INSERT INTO maintenance_history (
                asset_id, event_date,
                action, technician, notes
            ) VALUES (?, ?, ?, ?, ?)
        """, (asset_id, event_date, action, technician, notes))

    flash("Maintenance record saved.", "success")
    return redirect(url_for("maintenance.index"))
