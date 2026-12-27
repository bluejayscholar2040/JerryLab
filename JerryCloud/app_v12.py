import os
import stat
from io import BytesIO
from pathlib import Path
from flask import abort, send_file
from werkzeug.utils import secure_filename
import app_v11 as v11

cloud = v11.cloud
app = cloud.app

MEDIA_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".mp4": "video/mp4",
    ".webm": "video/webm"
}

v11.CATEGORIES["Videos"].add(".webm")

v11.PAGE = v11.PAGE.replace("v1.1", "v1.2")

v11.PAGE = v11.PAGE.replace(
    "Download</a></td>",
    """
    Download</a>
    {% if file.name.rsplit('.', 1)[-1]|lower
          in ['jpg', 'jpeg', 'png', 'gif', 'webp', 'mp4', 'webm'] %}
    | <a href="{{ url_for('preview', name=file.name) }}"
         target="_blank" rel="noopener">Preview</a>
    {% endif %}
    </td>
    """
)

@app.route("/preview/<name>")
def preview(name):
    if not name or secure_filename(name) != name:
        abort(404)

    extension = Path(name).suffix.lower()

    if extension not in MEDIA_TYPES:
        abort(415)

    with cloud.storage() as fd:
        try:
            handle = os.open(
                name,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=fd
            )
        except OSError:
            abort(404)

        with os.fdopen(handle, "rb") as file:
            info = os.fstat(file.fileno())

            if not stat.S_ISREG(info.st_mode):
                abort(404)

            limit = 5 * 1024 * 1024
            if info.st_size > limit:
                abort(413)

            data = file.read(limit + 1)
            if len(data) > limit:
                abort(413)

    response = send_file(
        BytesIO(data),
        mimetype=MEDIA_TYPES[extension],
        download_name=name,
        as_attachment=False,
        conditional=True
    )

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"

    return response

if __name__ == "__main__":
    client = app.test_client()

    for url in ["/", "/?category=Photos", "/?category=Videos"]:
        response = client.get(url)
        print(url, response.status_code)
        assert response.status_code == 200

    print("JerryCloud v1.2 dashboard tests passed.")
    app.run(host="127.0.0.1", port=8004)
