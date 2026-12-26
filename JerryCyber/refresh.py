
import subprocess
import sys
from pathlib import Path
from datetime import datetime

base = Path(__file__).resolve().parent

print("JerryCyber update:", datetime.now().isoformat())

for script in [
    "cyber_news.py",
    "news_collector.py",
    "daily_briefing.py"
]:
    print("Running:", script, flush=True)

    subprocess.run(
        [sys.executable, str(base / script)],
        cwd=base,
        check=True,
        timeout=180
    )

print("Update finished. Review any source warnings above.")
