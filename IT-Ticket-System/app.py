import sqlite3
from contextlib import closing
from flask import Flask, render_template, request, redirect, url_for
from ticket_system import DB_NAME, initialize_database, create_ticket

app = Flask(__name__)
initialize_database()



@app.get("/")
def dashboard():
    keyword = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    pattern = f"%{keyword}%"

    with closing(sqlite3.connect(DB_NAME)) as connection:
        connection.row_factory = sqlite3.Row

        tickets = connection.execute("""
            SELECT id, title, description, priority, status
            FROM tickets
            WHERE (title LIKE ? OR description LIKE ?)
            AND (? = '' OR status = ?)
            AND (? = '' OR priority = ?)
            ORDER BY id DESC
        """, (
            pattern, pattern,
            status, status,
            priority, priority
        )).fetchall()

        stats = connection.execute("""
            SELECT COUNT(*) AS total,
            COUNT(CASE WHEN status = 'Open' THEN 1 END) AS open_count,
            COUNT(CASE WHEN status = 'In Progress' THEN 1 END) AS in_progress,
            COUNT(CASE WHEN status = 'Resolved' THEN 1 END) AS resolved
            FROM tickets
        """).fetchone()

        priority_counts = dict(connection.execute("""
            SELECT priority, COUNT(*)
            FROM tickets
            GROUP BY priority
        """).fetchall())


    return render_template(
        "dashboard.html",
        tickets=tickets,
        total=stats["total"],
        open_count=stats["open_count"],
        in_progress=stats["in_progress"],
        resolved=stats["resolved"],
        priority_counts=priority_counts,
        keyword=keyword,
        status_filter=status,
        priority_filter=priority
    )


@app.post("/tickets/create")
def submit_ticket():
    try:
        ticket_id = create_ticket(
            request.form.get("title", ""),
            request.form.get("description", ""),
            request.form.get("priority", "")
        )

        return redirect(url_for(
            "dashboard",
            notice=f"Ticket #{ticket_id} created successfully."
        ))

    except ValueError as error:
        return redirect(url_for("dashboard", error=str(error)))


@app.get("/health")
def health():
    return {"status": "online", "version": "2.0"}


from ticket_system import update_ticket_status


@app.post("/tickets/<int:ticket_id>/status")
def change_status(ticket_id):
    try:
        status = request.form.get("status", "")
        updated = update_ticket_status(ticket_id, status)

        if not updated:
            return redirect(url_for(
                "dashboard", error="Ticket not found."
            ))

        return redirect(url_for(
            "dashboard",
            notice=f"Ticket #{ticket_id} status updated."
        ))

    except ValueError as error:
        return redirect(url_for("dashboard", error=str(error)))

from flask import abort


def initialize_notes():
    with closing(sqlite3.connect(DB_NAME)) as connection, connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS ticket_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL,
                note_type TEXT NOT NULL
                    CHECK(note_type IN ('Work Note', 'Resolution Note')),
                note TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(ticket_id) REFERENCES tickets(id)
            )
        """)


initialize_notes()


@app.get("/tickets/<int:ticket_id>")
def ticket_detail(ticket_id):
    with closing(sqlite3.connect(DB_NAME)) as connection:
        connection.row_factory = sqlite3.Row

        ticket = connection.execute(
            "SELECT * FROM tickets WHERE id = ?",
            (ticket_id,)
        ).fetchone()

        if ticket is None:
            abort(404)

        notes = connection.execute("""
            SELECT * FROM ticket_notes
            WHERE ticket_id = ?
            ORDER BY id DESC
        """, (ticket_id,)).fetchall()

    return render_template(
        "ticket_detail.html", ticket=ticket, notes=notes
    )


@app.post("/tickets/<int:ticket_id>/notes")
def add_note(ticket_id):
    note = request.form.get("note", "").strip()
    note_type = request.form.get("note_type", "")

    if not note or len(note) > 2000:
        abort(400, "Enter a note of 1 to 2000 characters.")

    if note_type not in ("Work Note", "Resolution Note"):
        abort(400, "Invalid note type.")

    with closing(sqlite3.connect(DB_NAME)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")

        ticket = connection.execute(
            "SELECT id FROM tickets WHERE id = ?",
            (ticket_id,)
        ).fetchone()

        if ticket is None:
            abort(404)

        connection.execute("""
            INSERT INTO ticket_notes (ticket_id, note_type, note)
            VALUES (?, ?, ?)
        """, (ticket_id, note_type, note))

    return redirect(url_for("ticket_detail", ticket_id=ticket_id))

import json
import secrets
from flask import session
from werkzeug.security import check_password_hash

credentials = json.loads(
    (DB_NAME.parent / "instance" / "credentials.json").read_text()
)

app.config.update(
    SECRET_KEY=credentials["secret_key"],
    SESSION_COOKIE_NAME="jerrylab_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)


@app.context_processor
def security_helpers():
    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)
        return session["csrf_token"]

    return {"csrf_token": csrf_token}


@app.before_request
def protect_application():
    if request.endpoint == "static":
        return

    if request.method == "POST":
        expected = session.get("csrf_token", "")
        supplied = request.form.get("csrf_token", "")

        if not expected or not secrets.compare_digest(
            expected.encode(), supplied.encode()
        ):
            abort(400, "Invalid security token.")

    if request.endpoint != "login":
        if session.get("user") != credentials["username"]:
            return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if username == credentials["username"] and check_password_hash(
            credentials["password_hash"], password
        ):
            session.clear()
            session["user"] = username
            return redirect(url_for("dashboard"))

        error = "Invalid username or password."

    return render_template("login.html", error=error)


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))
