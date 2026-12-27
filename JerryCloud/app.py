import os
import sys
import stat
import json
import plistlib
import secrets
import shutil
import subprocess
from pathlib import Path
from contextlib import contextmanager
from flask import (
    Flask, request, redirect, url_for,
    render_template_string, send_file,
    session, abort
)
from werkzeug.utils import secure_filename

MOUNT = Path("/Volumes/Blue Jay 1")
FOLDER = "JerryCloud-Lab"
CONFIG = Path(__file__).with_name("storage.json")

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024
app.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]

def volume_uuid():
    if not MOUNT.is_mount():
        raise RuntimeError("External drive is not mounted.")

    info = plistlib.loads(subprocess.check_output(
        ["/usr/sbin/diskutil", "info", "-plist", str(MOUNT)],
        timeout=10
    ))

    if not info.get("VolumeUUID"):
        raise RuntimeError("Cannot identify external volume.")

    return info["VolumeUUID"]

def setup_storage():
    identity = volume_uuid()


    fd = os.open(str(MOUNT), os.O_RDONLY | os.O_DIRECTORY)
    try:
        if volume_uuid() != identity:
            raise RuntimeError("Storage changed during setup.")
        os.mkdir(FOLDER, mode=0o700, dir_fd=fd)
    finally:
        os.close(fd)

    CONFIG.write_text(json.dumps({"volume_uuid": identity}))
    print("JerryCloud storage created successfully.")

@contextmanager
def storage():
    try:
        config = json.loads(CONFIG.read_text())
        if volume_uuid() != config["volume_uuid"]:
            raise RuntimeError("Incorrect external volume.")

        fd = os.open(
            str(MOUNT / FOLDER),
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        )
    except Exception:
        abort(503, description="JerryCloud storage unavailable.")

    try:
        yield fd
    finally:
        os.close(fd)

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JerryCloud</title>
<style>
* { box-sizing: border-box; }
body {
    background: #0b1220;
    color: #e2e8f0;
    font-family: Arial, sans-serif;
    margin: 0;
}
header {
    background: #162235;
    padding: 28px;
    border-bottom: 1px solid #334155;
}
h1 { color: #7dd3fc; margin: 0; }
main { max-width: 1000px; margin: auto; padding: 24px; }
.card {
    background: #162235;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 20px;
}
.stats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 16px;
}
strong { color: #7dd3fc; font-size: 30px; }
button {
    background: #7dd3fc;
    color: #0b1220;
    padding: 12px 20px;
    border: none;
    border-radius: 8px;
    cursor: pointer;
    font-weight: bold;
}
input { margin: 12px 0; max-width: 100%; }
a { color: #7dd3fc; }
table { width: 100%; border-collapse: collapse; }
td, th {
    padding: 12px;
    text-align: left;
    border-bottom: 1px solid #334155;
    overflow-wrap: anywhere;
}
</style>
</head>
<body>
<header>
<h1>JerryCloud</h1>
<p>Personal Cloud Storage v1.0</p>
</header>
<main>
<div class="stats">
<div class="card">
<p>Stored Files</p>
<strong>{{ files|length }}</strong>
</div>
<div class="card">
<p>Available Drive Space</p>
<strong>{{ free }} GiB</strong>
</div>
<div class="card">
<p>Storage Status</p>
<strong>Online</strong>
</div>
</div>

<div class="card">
<h2>Upload File</h2>
<form action="/upload" method="post"
      enctype="multipart/form-data">
<input type="hidden" name="token" value="{{ token }}">
<input type="file" name="file" required>
<button type="submit">Upload</button>
</form>
<p>Test files only. Maximum request size: 50 MB.</p>
</div>

<div class="card">
<h2>My Files</h2>
<table>
<tr><th>Filename</th><th>Size</th><th>Action</th></tr>
{% for file in files %}
<tr>
<td>{{ file.name }}</td>
<td>{{ file.size }} bytes</td>
<td><a href="{{ url_for('download', name=file.name) }}">
Download</a></td>
</tr>
{% else %}
<tr><td colspan="3">No files uploaded yet.</td></tr>
{% endfor %}
</table>
</div>
</main>
</body>
</html>
"""

@app.route("/")
def dashboard():
    token = session.setdefault("token", secrets.token_hex(32))

    with storage() as fd:
        files = []
        for name in sorted(os.listdir(fd)):
            info = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISREG(info.st_mode):
                files.append({"name": name, "size": info.st_size})

        usage = os.fstatvfs(fd)
        free = round(usage.f_bavail * usage.f_frsize / 1024**3, 1)

    return render_template_string(
        PAGE, files=files, free=free, token=token
    )

@app.route("/upload", methods=["POST"])
def upload():
    if not session.get("token") or request.form.get("token") != session["token"]:
        abort(403)

    file = request.files.get("file")
    if not file or not file.filename:
        abort(400)

    name = secure_filename(file.filename)[:150]
    if not name:
        abort(400)

    name = secrets.token_hex(4) + "_" + name

    with storage() as fd:
        output = os.open(
            name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=fd
        )
        try:
            with os.fdopen(output, "wb") as target:
                shutil.copyfileobj(file.stream, target)
        except Exception:
            os.unlink(name, dir_fd=fd)
            raise

    return redirect(url_for("dashboard"))

@app.route("/download/<name>")
def download(name):
    if not name or secure_filename(name) != name:
        abort(404)

    with storage() as fd:
        try:
            handle = os.open(
                name,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=fd
            )
        except OSError:
            abort(404)

        if not stat.S_ISREG(os.fstat(handle).st_mode):
            os.close(handle)
            abort(404)

        return send_file(
            os.fdopen(handle, "rb"),
            as_attachment=True,
            download_name=name
        )

if __name__ == "__main__":
    if "--setup" in sys.argv:
        setup_storage()
    else:
        app.run(host="127.0.0.1", port=8004)
