import os
import stat
import json
import secrets
import hashlib
import zipfile
import threading
from io import BytesIO
from getpass import getpass
from pathlib import Path
from datetime import datetime, timedelta
from flask import (
    request, session, redirect, url_for,
    render_template_string, send_file, abort
)
from werkzeug.security import (
    generate_password_hash, check_password_hash
)
from werkzeug.utils import secure_filename
import app_v12 as v12

app = v12.app
cloud = v12.cloud
v11 = v12.v11

QUOTA = 25 * 1024 * 1024
LOCK = threading.Lock()

CONFIG = (
    Path.home() / ".config" / "jerrycloud" / "auth.json"
)

if not CONFIG.exists():
    CONFIG.parent.mkdir(
        parents=True, exist_ok=True, mode=0o700
    )

    password = getpass("Create JerryCloud password: ")
    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    if not 12 <= len(password) <= 128:
        raise SystemExit("Use 12-128 characters.")

    account = {
        "username": "jerry",
        "password_hash": generate_password_hash(
            password, method="pbkdf2:sha256:1000000"
        ),
        "secret_key": secrets.token_hex(32)
    }

    fd = os.open(
        str(CONFIG),
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600
    )

    with os.fdopen(fd, "w") as file:
        json.dump(account, file)

    print("Administrator account created.")

account = json.loads(CONFIG.read_text())

app.secret_key = account["secret_key"]

app.config.update(
    SESSION_COOKIE_NAME="jerrycloud_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30)
)

STYLE = """
<style>
* { box-sizing: border-box; }
body {
    background: #0b1220;
    color: #e2e8f0;
    font-family: Arial, sans-serif;
    max-width: 1100px;
    margin: auto;
    padding: 28px;
}
h1,h2 { color: #7dd3fc; }
a { color: #7dd3fc; margin-right: 14px; }
.card {
    background: #162235;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 24px;
    margin: 20px 0;
}
input,button {
    padding: 12px;
    border-radius: 8px;
    font: inherit;
}
input {
    width: 100%;
    margin: 10px 0;
    background: #0b1220;
    color: white;
    border: 1px solid #334155;
}
button {
    background: #7dd3fc;
    color: #0b1220;
    border: none;
    font-weight: bold;
    cursor: pointer;
}
meter { width: 100%; height: 24px; }
.error { color: #fca5a5; }
</style>
"""

NAV = """
<nav>
<a href="/">My Files</a>
<a href="/analytics">Analytics</a>
<a href="/backups">Backups</a>
<form action="/logout" method="post"
      style="display:inline">
<input type="hidden" name="token" value="{{ token }}">
<button type="submit">Sign Out</button>
</form>
</nav>
"""

def page(title, content, **context):
    template = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ title }} - JerryCloud</title>
    """ + STYLE + """
    </head>
    <body>
    <h1>JerryCloud</h1>
    """ + content + "</body></html>"

    return render_template_string(
        template, title=title, **context
    )

def csrf_token():
    return session.setdefault(
        "token", secrets.token_hex(32)
    )

def check_csrf():
    expected = session.get("token")
    if not expected or request.form.get("token") != expected:
        abort(403)

@app.before_request
def require_login():
    if request.endpoint == "login":
        return

    if session.get("user") != account["username"]:
        if request.method == "GET":
            return redirect(url_for("login"))
        abort(401)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    token = csrf_token()

    if request.method == "POST":
        check_csrf()

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if (
            username == account["username"]
            and len(password) <= 128
            and check_password_hash(
                account["password_hash"], password
            )
        ):
            session.clear()
            session["user"] = username
            session.permanent = True
            return redirect(url_for("dashboard"))

        error = "Invalid username or password."

    content = """
    <div class="card">
    <h2>Sign In</h2>
    {% if error %}<p class="error">{{ error }}</p>{% endif %}
    <form method="post">
    <input type="hidden" name="token" value="{{ token }}">
    <label for="username">Username</label>
    <input id="username" name="username"
           autocomplete="username" required>
    <label for="password">Password</label>
    <input id="password" name="password"
           type="password" autocomplete="current-password" required>
    <button type="submit">Sign In</button>
    </form>
    </div>
    """

    return page(
        "Login", content, token=token, error=error
    ), 401 if error else 200

@app.route("/logout", methods=["POST"])
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("login"))

@app.after_request
def privacy_headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

def entries(fd):
    results = []

    for name in sorted(os.listdir(fd)):
        if secure_filename(name) != name:
            continue

        try:
            info = os.stat(
                name, dir_fd=fd, follow_symlinks=False
            )
        except FileNotFoundError:
            continue

        if stat.S_ISREG(info.st_mode):
            results.append({
                "name": name,
                "size": info.st_size,
                "category": v11.categorize(name)
            })

    return results

original_upload = app.view_functions["upload"]

def quota_upload():
    with LOCK:
        with cloud.storage() as fd:
            used = sum(f["size"] for f in entries(fd))

        incoming = request.content_length

        if incoming is None or used + incoming > QUOTA:
            abort(413, description="Local test storage limit reached.")

        return original_upload()

app.view_functions["upload"] = quota_upload

@app.route("/analytics")
def analytics():
    with cloud.storage() as fd:
        files = entries(fd)
        info = os.fstatvfs(fd)

    used = sum(f["size"] for f in files)
    free = info.f_bavail * info.f_frsize

    categories = {}

    for file in files:
        item = categories.setdefault(
            file["category"], {"count": 0, "bytes": 0}
        )
        item["count"] += 1
        item["bytes"] += file["size"]

    content = NAV + """
    <div class="card">
    <h2>Storage Analytics</h2>
    <h3>Total Files: {{ count }}</h3>
    <p>Test Storage Used: {{ used }} MB</p>
    <p>Internal Disk Free: {{ free }} GB</p>
    <p>Test Quota: 25 MiB</p>
    <meter min="0" max="100" value="{{ percent }}"></meter>
    <p>{{ percent }}% of test quota used</p>
    </div>

    <div class="card">
    <h2>File Categories</h2>
    {% for name, item in categories.items() %}
    <p>{{ name }}: {{ item.count }} files</p>
    <meter min="0" max="{{ count or 1 }}"
           value="{{ item.count }}"></meter>
    {% else %}
    <p>No files yet.</p>
    {% endfor %}
    </div>
    """

    return page(
        "Analytics", content,
        token=csrf_token(),
        count=len(files),
        used=round(used / 1024**2, 3),
        free=round(free / 1024**3, 2),
        percent=round(min(100, used / QUOTA * 100), 2),
        categories=categories
    )

@app.route("/backups")
def backups():
    content = NAV + """
    <div class="card">
    <h2>Backup Management</h2>
    <p>Export your test files as a ZIP archive.</p>
    <p>Includes a SHA-256 file integrity manifest.</p>
    <p>Account credentials are excluded.</p>
    <form action="/backups/export" method="post">
    <input type="hidden" name="token" value="{{ token }}">
    <button type="submit">Export Backup</button>
    </form>
    <p>Save the archive to a separate, healthy storage device.</p>
    </div>
    """

    return page(
        "Backups", content, token=csrf_token()
    )

@app.route("/backups/export", methods=["POST"])
def export_backup():
    check_csrf()

    output = BytesIO()
    manifest = []
    remaining = QUOTA

    with LOCK:
        with cloud.storage() as fd:
            files = entries(fd)

            if len(files) > 500:
                abort(413)

            with zipfile.ZipFile(
                output, "w", zipfile.ZIP_DEFLATED
            ) as archive:

                for item in files:
                    name = item["name"]

                    handle = os.open(
                        name,
                        os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                        dir_fd=fd
                    )

                    with os.fdopen(handle, "rb") as file:
                        if not stat.S_ISREG(
                            os.fstat(file.fileno()).st_mode
                        ):
                            abort(400)

                        data = file.read(remaining + 1)

                    if len(data) > remaining:
                        abort(413)

                    remaining -= len(data)

                    archive.writestr("files/" + name, data)

                    manifest.append({
                        "file": name,
                        "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest()
                    })

                archive.writestr(
                    "manifest.json",
                    json.dumps(manifest, indent=2)
                )

    output.seek(0)

    filename = datetime.now().strftime(
        "JerryCloud-backup-%Y%m%d-%H%M%S.zip"
    )

    return send_file(
        output,
        mimetype="application/zip",
        as_attachment=True,
        download_name=filename
    )

v11.PAGE = v11.PAGE.replace(
    "v1.2", "v1.5"
).replace(
    "</header>", NAV + "</header>"
)

if __name__ == "__main__":
    client = app.test_client()

    assert client.get("/").status_code == 302
    assert client.get("/analytics").status_code == 302
    assert client.get("/backups").status_code == 302

    print("Authentication protection: PASS")

    with client.session_transaction() as session:
        session["user"] = account["username"]
        session["token"] = "internal-test-token"

    for route in ["/", "/analytics", "/backups"]:
        response = client.get(route)
        assert response.status_code == 200
        print(route, "PASS")

    print("All dashboard tests passed.")
    print("JerryCloud available on port 8004.")

    app.run(host="127.0.0.1", port=8004)
