import sys
import subprocess
from datetime import datetime, timezone
from contextlib import closing
from alerts import (
    connect, check_alerts,
    notify_alerts, send_notification
)
from pathlib import Path

if "--alerts-only" in sys.argv:
    check_alerts()
    notify_alerts()
    print("Saved prices checked.")
    raise SystemExit(0)

started = datetime.now(timezone.utc).isoformat()

subprocess.run([
    sys.executable, "collect_market.py"
], check=True, timeout=180)

check_alerts(since=started)
notify_alerts()

lines = ["JERRYMARKET DAILY BRIEFING", ""]

with closing(connect()) as c:
    symbols = c.execute("""
        SELECT DISTINCT symbol
        FROM daily_prices
        ORDER BY symbol
    """).fetchall()

    for stock in symbols:
        records = c.execute("""
            SELECT trade_date, close, collected_at
            FROM daily_prices
            WHERE symbol = ?
            ORDER BY trade_date DESC
            LIMIT 2
        """, (stock["symbol"],)).fetchall()

        latest = records[0]

        change = (
            (latest["close"] / records[1]["close"] - 1) * 100
            if len(records) == 2 and records[1]["close"]
            else None
        )

        lines.append(f'{stock["symbol"]}: ${latest["close"]:.2f}')
        lines.append(f'Trading date: {latest["trade_date"]}')

        if change is not None:
            lines.append(f"Daily change: {change:+.2f}%")

        if latest["collected_at"] < started:
            lines.append("Using previously collected data.")

        lines.append("")

folder = Path("reports")
folder.mkdir(exist_ok=True)

file = folder / f"market-{datetime.now():%Y-%m-%d}.txt"
file.write_text("\n".join(lines))

print("\n".join(lines))
print("Report saved:", file)

send_notification(
    "JerryMarket Intelligence",
    "Your daily market briefing is ready.",
    73000
)
