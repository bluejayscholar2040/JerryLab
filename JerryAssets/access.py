import csv
import io
import json
import secrets
import sqlite3
from pathlib import Path
from datetime import date, timedelta
from flask import (
    Blueprint, current_app, request, session,
    redirect, url_for, render_template, Response,
    abort, flash
)
from werkzeug.security import check_password_hash

bp = Blueprint("access", __name__)

def configure(app):
    path = Path.home() / ".config" / "jerryassets" / "auth.json"
    config = json.loads(path.read_text())

    app.config.update(
        SECRET_KEY=config["secret"],
        JERRYASSETS_USERNAME=config["username"],
        JERRYASSETS_PASSWORD_HASH=config["password_hash"],
        SESSION_COOKIE_NAME="jerryassets_session",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8)
    )

    app.register_blueprint(bp)

    @app.before_request
    def require_login():
        if request.endpoint in ("access.login", "static"):
            return None

        if session.get("authenticated") is True:
            return None

        if request.method not in ("GET", "HEAD"):
            abort(401)

        return redirect(url_for("access.login"))

def valid_csrf():
    token = request.form.get("csrf", "")
    expected = session.get("csrf", "")

    return bool(expected) and secrets.compare_digest(
        token.encode(), expected.encode()
    )

@bp.route("/login", methods=["GET", "POST"])
def login():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(32)

    if request.method == "POST":
        if not valid_csrf():
            abort(400)

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        valid = check_password_hash(
            current_app.config["JERRYASSETS_PASSWORD_HASH"],
            password
        )

        if username == current_app.config["JERRYASSETS_USERNAME"] and valid:
            session.clear()
            session["authenticated"] = True
            session["csrf"] = secrets.token_hex(32)
            session.permanent = True
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.")

    return render_template("login.html")

@bp.post("/logout")
def logout():
    if not valid_csrf():
        abort(400)

    session.clear()
    return redirect(url_for("access.login"))

def safe_cell(value):
    if value is None:
        return ""

    text = str(value)

    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        return "'" + text

    return text

def export_csv(query, name):
    with sqlite3.connect(
        current_app.config["DATABASE"]
    ) as conn:
        cursor = conn.execute(query)
        headers = [column[0] for column in cursor.description]
        rows = cursor.fetchall()

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(headers)

    for row in rows:
        writer.writerow([safe_cell(value) for value in row])

    filename = name + "-" + date.today().isoformat() + ".csv"

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="' + filename + '"',
            "Cache-Control": "no-store"
        }
    )

@bp.get("/export/inventory.csv")
def inventory_export():
    return export_csv(
        "SELECT * FROM assets ORDER BY asset_tag",
        "jerryassets-inventory"
    )

@bp.get("/export/maintenance.csv")
def maintenance_export():
    return export_csv("""
        SELECT a.asset_tag, m.event_date,
        m.action, m.technician, m.notes
        FROM maintenance_history m
        JOIN assets a ON a.id = m.asset_id
        ORDER BY m.event_date DESC
    """, "jerryassets-maintenance")
