import sqlite3
import secrets
from pathlib import Path
from flask import (
    Blueprint, current_app, request, session,
    render_template, redirect, url_for, abort, flash
)

bp = Blueprint("ticket_links", __name__)

TICKET_DB = (
    Path.home() / "JerryLab" /
    "IT-Ticket-System" / "tickets.db"
)

def initialize(database):
    with sqlite3.connect(database) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS asset_ticket_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id INTEGER NOT NULL,
                ticket_id INTEGER NOT NULL,
                linked_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(asset_id, ticket_id),
                FOREIGN KEY(asset_id) REFERENCES assets(id)
            )
        """)

def assets_connection():
    conn = sqlite3.connect(current_app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def tickets_connection():
    conn = sqlite3.connect(
        TICKET_DB.as_uri() + "?mode=ro",
        uri=True
    )

    conn.row_factory = sqlite3.Row
    return conn

def valid_csrf():
    expected = session.get("csrf", "")
    actual = request.form.get("csrf", "")

    return bool(expected) and secrets.compare_digest(
        actual.encode(), expected.encode()
    )

@bp.get("/ticket-links")
def index():
    with assets_connection() as conn:
        assets = conn.execute("""
            SELECT id, asset_tag, model, status
            FROM assets ORDER BY asset_tag
        """).fetchall()

        links = conn.execute("""
            SELECT l.*, a.asset_tag, a.model
            FROM asset_ticket_links l
            JOIN assets a ON a.id = l.asset_id
            ORDER BY l.id DESC
        """).fetchall()

    tickets = []
    details = {}
    error = None

    try:
        with tickets_connection() as conn:
            tickets = conn.execute("""
                SELECT id, title, priority, status
                FROM tickets ORDER BY id DESC LIMIT 200
            """).fetchall()

            details = {ticket["id"]: ticket for ticket in tickets}

            for link in links:
                ticket_id = link["ticket_id"]

                if ticket_id not in details:
                    record = conn.execute("""
                        SELECT id, title, priority, status
                        FROM tickets WHERE id = ?
                    """, (ticket_id,)).fetchone()

                    if record is not None:
                        details[ticket_id] = record

    except sqlite3.Error:
        error = "Service Desk database temporarily unavailable."

    return render_template(
        "ticket_links.html",
        assets=assets,
        tickets=tickets,
        links=links,
        details=details,
        error=error
    )

@bp.post("/ticket-links/add")
def add():
    if not valid_csrf():
        abort(400)

    asset_id = request.form.get("asset_id", type=int)
    ticket_id = request.form.get("ticket_id", type=int)

    if not asset_id or not ticket_id:
        abort(400)

    try:
        with tickets_connection() as conn:
            ticket = conn.execute(
                "SELECT id FROM tickets WHERE id = ?",
                (ticket_id,)
            ).fetchone()

        if ticket is None:
            abort(404)

    except sqlite3.Error:
        flash("Service Desk database unavailable.", "error")
        return redirect(url_for("ticket_links.index"))

    with assets_connection() as conn:
        asset = conn.execute(
            "SELECT id FROM assets WHERE id = ?",
            (asset_id,)
        ).fetchone()

        if asset is None:
            abort(404)

        result = conn.execute("""
            INSERT INTO asset_ticket_links (
                asset_id, ticket_id
            )
            VALUES (?, ?)
            ON CONFLICT(asset_id, ticket_id) DO NOTHING
        """, (asset_id, ticket_id))

    if result.rowcount:
        flash("Ticket linked successfully.", "success")
    else:
        flash("This asset and ticket are already linked.", "error")

    return redirect(url_for("ticket_links.index"))

@bp.post("/ticket-links/remove")
def remove():
    if not valid_csrf():
        abort(400)

    link_id = request.form.get("link_id", type=int)

    if not link_id:
        abort(400)

    with assets_connection() as conn:
        conn.execute(
            "DELETE FROM asset_ticket_links WHERE id = ?",
            (link_id,)
        )

    return redirect(url_for("ticket_links.index"))
