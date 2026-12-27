import http.client
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, render_template_string, jsonify

app = Flask(__name__)

app.config["TRUSTED_HOSTS"] = [
    "127.0.0.1", "localhost"
]

SERVICES = [
    {
        "name": "IT Service Desk",
        "port": 8000,
        "description": "IT tickets and incident management"
    },
    {
        "name": "JerryCyber",
        "port": 8002,
        "description": "Cybersecurity news and intelligence"
    },
    {
        "name": "JerryMarket",
        "port": 8003,
        "description": "Financial market intelligence"
    },
    {
        "name": "JerryCloud",
        "port": 8004,
        "description": "Personal cloud storage"
    }
]

def check_service(service):
    result = dict(service)
    start = time.perf_counter()

    connection = http.client.HTTPConnection(
        "127.0.0.1", service["port"], timeout=2
    )

    try:
        connection.request("HEAD", "/")
        response = connection.getresponse()

        result["status"] = (
            "Online" if 200 <= response.status < 400
            else "Needs attention"
        )
        result["http"] = response.status
        result["latency"] = round(
            (time.perf_counter() - start) * 1000, 1
        )

    except OSError:
        result["status"] = "Offline"
        result["http"] = None
        result["latency"] = None

    except http.client.HTTPException:
        result["status"] = "Needs attention"
        result["http"] = None
        result["latency"] = None

    finally:
        connection.close()

    return result

def service_status():
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(check_service, SERVICES))

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="30">
<title>JerryHub</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    background: #0b1220;
    color: #e2e8f0;
    font-family: Arial, sans-serif;
}
header {
    background: #162235;
    border-bottom: 1px solid #334155;
    padding: 28px;
}
h1,h2 { margin-top: 0; }
h1 { color: #7dd3fc; }
main {
    max-width: 1100px;
    margin: auto;
    padding: 24px;
}
.grid {
    display: grid;
    grid-template-columns: repeat(auto-fit,minmax(260px,1fr));
    gap: 20px;
}
.card {
    background: #162235;
    border: 1px solid #334155;
    padding: 24px;
    border-radius: 14px;
}
.online { color: #86efac; }
.offline { color: #fca5a5; }
.warning { color: #fbbf24; }
.button {
    display: inline-block;
    padding: 12px 18px;
    background: #7dd3fc;
    color: #0b1220;
    text-decoration: none;
    border-radius: 8px;
    font-weight: bold;
}
a { color: #7dd3fc; }
small { color: #94a3b8; }
</style>
</head>
<body>
<header>
<h1>JerryHub</h1>
<p>JerryLab Application Management</p>
</header>

<main>
<div class="grid">
<div class="card">
<h2>{{ services|length }}</h2>
<p>Registered Applications</p>
</div>
<div class="card">
<h2 class="online">{{ online }}</h2>
<p>Applications Online</p>
</div>
<div class="card">
<h2 class="offline">{{ offline }}</h2>
<p>Applications Offline</p>
</div>
</div>

<h2 style="margin-top:28px">Applications</h2>

<div class="grid">
{% for service in services %}
<div class="card">
<h2>{{ service.name }}</h2>
<p>{{ service.description }}</p>

<p class="{% if service.status == 'Online' %}online
{% elif service.status == 'Offline' %}offline
{% else %}warning{% endif %}">
{{ service.status }}
</p>

<p>Port: {{ service.port }}</p>

{% if service.latency is not none %}
<p>Response: {{ service.latency }} ms</p>
{% endif %}

<a class="button"
href="http://127.0.0.1:{{ service.port }}/">
Open Application
</a>
</div>
{% endfor %}
</div>

<h2 style="margin-top:28px">Portfolio</h2>

<div class="card">
<p><a href="https://github.com/bluejayscholar2040/JerryLab">
JerryLab GitHub Repository
</a></p>

<p><a href="https://bluejayscholar2040.github.io/">
Professional Portfolio
</a></p>
</div>

<p><small>Last checked: {{ checked }}.
Refreshes every 30 seconds.</small></p>

</main>
</body>
</html>
"""

@app.route("/")
def dashboard():
    services = service_status()

    return render_template_string(
        PAGE,
        services=services,
        online=sum(s["status"] == "Online" for s in services),
        offline=sum(s["status"] == "Offline" for s in services),
        checked=datetime.now().strftime("%H:%M:%S")
    )

@app.route("/api/status")
def api_status():
    return jsonify(service_status())


from monitoring import install_monitoring
install_monitoring(app)

PAGE = PAGE.replace(
    "</header>",
    '<p><a href="/system">System Monitoring</a></p></header>'
)

if __name__ == "__main__":
    print("Starting JerryHub...")
    app.run(host="127.0.0.1", port=8005)
