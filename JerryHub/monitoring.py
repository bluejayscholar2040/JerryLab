import os
import re
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from flask import render_template_string

HOME = Path.home()
LOGS = HOME / "Library/Logs/JerryLab"

LABELS = {
    "com.jerrylab.ticket": "IT Service Desk",
    "com.jerrylab.cyber": "JerryCyber",
    "com.jerrylab.market": "JerryMarket",
    "com.jerrylab.cloud": "JerryCloud",
    "com.jerrylab.hub": "JerryHub",
    "com.jerrylab.cyberdaily": "Daily Cyber Briefing",
    "com.jerrylab.marketnews": "Daily Market News"
}

def command(args):
    try:
        return subprocess.check_output(
            args, text=True, timeout=3,
            stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return ""

def memory():
    total = command(["/usr/sbin/sysctl", "-n", "hw.memsize"])
    raw = command(["/usr/bin/vm_stat"])

    match = re.search(r"page size of (\d+) bytes", raw)

    if not total.isdigit() or not match:
        return None

    page_size = int(match.group(1))

    def pages(label):
        match = re.search(
            rf"^{re.escape(label)}:\s+(\d+)",
            raw,
            re.MULTILINE
        )
        return int(match.group(1)) if match else 0

    active = (
        pages("Pages active")
        + pages("Pages wired down")
        + pages("Pages occupied by compressor")
    ) * page_size

    total = int(total)

    return {
        "total": round(total / 1024**3, 2),
        "active": round(active / 1024**3, 2),
        "percent": round(min(100, active / total * 100), 1)
    }

def jobs():
    raw = command(["/bin/launchctl", "list"])
    registered = {}

    for line in raw.splitlines():
        parts = line.split()

        if len(parts) == 3 and parts[2] in LABELS:
            registered[parts[2]] = parts[:2]

    output = []

    for label, name in LABELS.items():
        pid, code = registered.get(label, ("-", "-"))
        elapsed = "-"

        if pid.isdigit():
            status = "Running"

            elapsed = command([
                "/bin/ps", "-p", pid, "-o", "etime="
            ]) or "-"

        elif label not in registered:
            status = "Not registered"

        elif code != "0":
            status = "Needs attention"

        elif label.endswith(("cyberdaily", "marketnews")):
            status = "Waiting for schedule"

        else:
            status = "Stopped"

        output.append({
            "name": name,
            "pid": pid,
            "status": status,
            "elapsed": elapsed,
            "exit_code": code
        })

    return output

def log_inventory():
    result = []

    if LOGS.exists():
        for path in sorted(LOGS.glob("*.log")):
            if path.is_file() and not path.is_symlink():
                info = path.stat()

                result.append({
                    "name": path.name,
                    "size": round(info.st_size / 1024, 2),
                    "modified": datetime.fromtimestamp(
                        info.st_mtime
                    ).strftime("%Y-%m-%d %H:%M")
                })

    return result

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="30">
<title>JerryHub System Monitoring</title>
<style>
* { box-sizing: border-box; }
body {
    background: #0b1220;
    color: #e2e8f0;
    font-family: Arial, sans-serif;
    margin: auto;
    padding: 24px;
    max-width: 1200px;
}
h1,h2 { color: #7dd3fc; }
a { color: #7dd3fc; }
.grid {
    display: grid;
    grid-template-columns: repeat(auto-fit,minmax(220px,1fr));
    gap: 18px;
}
.card {
    background: #162235;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 18px;
}
strong {
    font-size: 30px;
    color: #7dd3fc;
}
meter { width: 100%; height: 22px; }
.warning { color: #fbbf24; }
.good { color: #86efac; }
table { width: 100%; border-collapse: collapse; }
th,td {
    padding: 12px;
    text-align: left;
    border-bottom: 1px solid #334155;
}
.scroll { overflow-x: auto; }
</style>
</head>
<body>
<h1>JerryHub System Monitoring</h1>
<p><a href="/">Return to Application Dashboard</a></p>

{% if low_storage %}
<div class="card warning">
<strong>Low Storage Warning</strong>
<p>Internal disk space is below the recommended lab threshold.</p>
</div>
{% endif %}

<div class="grid">
<div class="card">
<h2>CPU Load</h2>
<strong>{{ load[0] }}</strong>
<p>{{ cores }} logical processors</p>
<p>5-minute load: {{ load[1] }}</p>
<p>15-minute load: {{ load[2] }}</p>
</div>

<div class="card">
<h2>Memory</h2>
{% if ram %}
<strong>{{ ram.active }} / {{ ram.total }} GiB</strong>
<p>Estimated active, wired and compressed memory</p>
<meter min="0" max="100" value="{{ ram.percent }}"></meter>
{% else %}
<p>Memory information unavailable.</p>
{% endif %}
</div>

<div class="card">
<h2>Internal Storage</h2>
<strong>{{ free }} GiB</strong>
<p>Available disk space</p>
<meter min="0" max="100" value="{{ used_percent }}"></meter>
<p>{{ used_percent }}% of capacity unavailable</p>
</div>
</div>

<div class="card scroll">
<h2>Background Services</h2>
<table>
<tr>
<th>Application</th><th>Status</th><th>PID</th>
<th>Process Age</th><th>Last Exit</th>
</tr>
{% for job in jobs %}
<tr>
<td>{{ job.name }}</td>
<td>{{ job.status }}</td>
<td>{{ job.pid }}</td>
<td>{{ job.elapsed }}</td>
<td>{{ job.exit_code }}</td>
</tr>
{% endfor %}
</table>
</div>

<div class="card scroll">
<h2>Centralized Log Inventory</h2>
<table>
<tr><th>Log File</th><th>Size (KB)</th><th>Modified</th></tr>
{% for log in logs %}
<tr>
<td>{{ log.name }}</td>
<td>{{ log.size }}</td>
<td>{{ log.modified }}</td>
</tr>
{% endfor %}
</table>
</div>

<p>Last updated: {{ checked }}. Refreshes every 30 seconds.</p>
</body>
</html>
"""

def install_monitoring(app):
    @app.route("/system")
    def system_monitor():
        disk = shutil.disk_usage(HOME)

        free = round(disk.free / 1024**3, 2)
        used_percent = round(
            (1 - disk.free / disk.total) * 100, 1
        )

        return render_template_string(
            PAGE,
            load=[round(x, 2) for x in os.getloadavg()],
            cores=os.cpu_count(),
            ram=memory(),
            free=free,
            used_percent=used_percent,
            low_storage=free < 25 or used_percent > 90,
            jobs=jobs(),
            logs=log_inventory(),
            checked=datetime.now().strftime("%H:%M:%S")
        )
