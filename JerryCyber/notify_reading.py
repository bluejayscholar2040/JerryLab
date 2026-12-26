
import shutil
import subprocess
import sys
from pathlib import Path
from reading_tracker import get_items

base = Path(__file__).resolve().parent

if "--refresh" in sys.argv:
    for script in [
        "cyber_news.py",
        "news_collector.py",
        "daily_briefing.py"
    ]:
        subprocess.run(
            [sys.executable, str(base / script)],
            cwd=base,
            check=True,
            timeout=180
        )

items = get_items()

articles = sum(
    i["kind"] == "article" and i["status"] == "Unread"
    for i in items
)

reports = sum(
    i["kind"] == "report" and i["status"] == "Unread"
    for i in items
)

viewed = sum(
    i["status"] == "Viewed" for i in items
)

message = (
    f"{articles} unread articles, "
    f"{reports} unread briefings, "
    f"{viewed} awaiting completion."
)

print(message)

command = shutil.which("termux-notification")

if not command:
    print("Termux notification support is not installed.")
elif articles or reports or viewed or "--test" in sys.argv:
    try:
        subprocess.run([
            command,
            "--id", "62026",
            "--title", "JerryCyber Intelligence",
            "--content", message
        ], timeout=30, check=True)
        print("Notification command completed.")
    except Exception as error:
        print("Notification unavailable:", error)
