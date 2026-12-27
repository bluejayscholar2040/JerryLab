import sqlite3
import secrets
from datetime import date
from pathlib import Path
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session, abort
)

app = Flask(__name__)

app.config.update(
    SECRET_KEY=secrets.token_hex(32),
    DATABASE=Path(__file__).with_name("assets.db"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Strict",
    MAX_CONTENT_LENGTH=65536,
    TRUSTED_HOSTS=["127.0.0.1", "localhost"]
)

STATUSES = (
    "Available", "Assigned",
    "Maintenance", "Retired"
)

FIELDS = (
    "asset_tag", "category", "manufacturer",
    "model", "serial_number", "assigned_to",
    "department", "location", "status",
    "condition", "purchase_date",
    "warranty_expiration", "notes"
)

def connect():
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def dashboard():
    q = request.args.get("q", "").strip()[:100]
    status = request.args.get("status", "")
    edit_id = request.args.get("edit", type=int)

    if status not in STATUSES:
        status = ""

    sql = "SELECT * FROM assets WHERE 1=1"
    params = []

    if q:
        sql += """
            AND (
                asset_tag LIKE ? OR
                manufacturer LIKE ? OR
                model LIKE ? OR
                assigned_to LIKE ? OR
                category LIKE ? OR
                department LIKE ?
            )
        """
        params.extend(["%" + q + "%"] * 6)

    if status:
        sql += " AND status = ?"
        params.append(status)

    sql += " ORDER BY asset_tag"

    with connect() as conn:
        assets = conn.execute(sql, params).fetchall()

        counts = dict(conn.execute("""
            SELECT status, COUNT(*)
            FROM assets GROUP BY status
        """).fetchall())

        selected = None

        if edit_id:
            selected = conn.execute(
                "SELECT * FROM assets WHERE id = ?",
                (edit_id,)
            ).fetchone()

            if selected is None:
                abort(404)

    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(32)

    return render_template(
        "dashboard.html",
        assets=assets,
        counts=counts,
        total=sum(counts.values()),
        statuses=STATUSES,
        selected=selected,
        fields=FIELDS,
        q=q,
        status=status
    )

@app.post("/assets/save")
def save_asset():
    token = request.form.get("csrf", "")

    if not session.get("csrf") or not secrets.compare_digest(
        token, session["csrf"]
    ):
        abort(400)

    values = {
        field: request.form.get(field, "").strip()
        for field in FIELDS
    }

    values["asset_tag"] = values["asset_tag"].upper()

    if not values["asset_tag"] or not values["category"]:
        flash("Asset tag and category are required.", "error")
        return redirect(url_for("dashboard"))

    if values["status"] not in STATUSES:
        abort(400)

    if any(len(value) > 250 for key, value in values.items()
           if key != "notes") or len(values["notes"]) > 4000:
        flash("A field exceeds its permitted length.", "error")
        return redirect(url_for("dashboard"))

    for field in ("purchase_date", "warranty_expiration"):
        if values[field]:
            try:
                date.fromisoformat(values[field])
            except ValueError:
                flash("Please enter valid dates.", "error")
                return redirect(url_for("dashboard"))

    asset_id = request.form.get("id", "")

    try:
        with connect() as conn:
            if asset_id:
                if not asset_id.isdigit():
                    abort(400)

                assignments = ", ".join(
                    field + " = ?" for field in FIELDS
                )

                result = conn.execute(
                    "UPDATE assets SET " + assignments +
                    " WHERE id = ?",
                    [values[field] for field in FIELDS] +
                    [int(asset_id)]
                )

                if result.rowcount != 1:
                    abort(404)

                flash("Asset updated successfully.", "success")

            else:
                columns = ", ".join(FIELDS)
                placeholders = ", ".join("?" for _ in FIELDS)

                conn.execute(
                    "INSERT INTO assets (" + columns +
                    ") VALUES (" + placeholders + ")",
                    [values[field] for field in FIELDS]
                )

                flash("Asset registered successfully.", "success")

    except sqlite3.IntegrityError:
        flash("Asset tag must be unique.", "error")

    return redirect(url_for("dashboard"))

from maintenance import bp as maintenance_bp
app.register_blueprint(maintenance_bp)

from access import configure
configure(app)

from ticket_links import bp as ticket_links_bp
app.register_blueprint(ticket_links_bp)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8007)
