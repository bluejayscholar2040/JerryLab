import os
import stat
import secrets
from pathlib import Path
from flask import request, session, render_template_string
from app_local import cloud

CATEGORIES = {
    "Photos": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv"},
    "Documents": {".pdf", ".docx", ".txt", ".csv", ".xlsx", ".pptx", ".md"},
    "Audio": {".mp3", ".wav", ".m4a", ".flac"},
    "Archives": {".zip", ".tar", ".gz", ".7z"}
}

def categorize(name):
    extension = Path(name).suffix.lower()

    for category, extensions in CATEGORIES.items():
        if extension in extensions:
            return category

    return "Other"

SEARCH_FORM = """
<h2>My Files</h2>
<form method="get">
<input type="search" name="q"
       placeholder="Search files..."
       value="{{ query }}">

<select name="category">
<option value="All">All Categories</option>
{% for item in categories %}
<option value="{{ item }}"
{% if category == item %}selected{% endif %}>
{{ item }}
</option>
{% endfor %}
</select>

<button type="submit">Search</button>
<a href="/">Clear</a>
</form>
<p>{{ files|length }} matching files</p>
"""

PAGE = cloud.PAGE.replace(
    "v1.0", "v1.1"
).replace(
    "<h2>My Files</h2>", SEARCH_FORM
).replace(
    "{{ files|length }}</strong>", "{{ total }}</strong>"
).replace(
    "<th>Size</th>", "<th>Category</th><th>Size</th>"
).replace(
    "<td>{{ file.size }} bytes</td>",
    "<td>{{ file.category }}</td><td>{{ file.size }} bytes</td>"
).replace(
    'colspan="3">No files uploaded yet.',
    'colspan="4">No matching files.'
).replace(
    "</style>",
    """
    select, input[type="search"] {
        background: #0b1220;
        color: #e2e8f0;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 12px;
    }
    </style>
    """
)

def dashboard():
    token = session.setdefault(
        "token", secrets.token_hex(32)
    )

    query = request.args.get("q", "").strip()
    category = request.args.get("category", "All")

    files = []
    total = 0

    with cloud.storage() as fd:
        for name in sorted(os.listdir(fd)):
            info = os.stat(
                name, dir_fd=fd, follow_symlinks=False
            )

            if not stat.S_ISREG(info.st_mode):
                continue

            total += 1
            kind = categorize(name)

            if query.lower() not in name.lower():
                continue

            if category != "All" and category != kind:
                continue

            files.append({
                "name": name,
                "size": info.st_size,
                "category": kind
            })

        usage = os.fstatvfs(fd)
        free = round(
            usage.f_bavail * usage.f_frsize / 1024**3, 1
        )

    return render_template_string(
        PAGE,
        files=files,
        total=total,
        free=free,
        token=token,
        query=query,
        category=category,
        categories=list(CATEGORIES) + ["Other"]
    )

cloud.app.view_functions["dashboard"] = dashboard

if __name__ == "__main__":
    client = cloud.app.test_client()

    for url in ["/", "/?q=test", "/?category=Documents"]:
        response = client.get(url)
        print(url, response.status_code)
        assert response.status_code == 200

    print("JerryCloud v1.1 tests passed.")
    cloud.app.run(host="127.0.0.1", port=8004)
