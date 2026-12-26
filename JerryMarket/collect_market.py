import sqlite3
import json
import urllib.request
import urllib.parse
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent

key = (
    Path.home()
    / ".config/jerrymarket/api_key"
).read_text().strip()

symbols = list(dict.fromkeys(
    s.strip().upper()
    for s in (BASE / "watchlist.txt").read_text().splitlines()
    if s.strip()
))

if not 1 <= len(symbols) <= 5:
    raise SystemExit("Watchlist must contain 1 to 5 symbols.")

successes = 0

with sqlite3.connect(BASE / "market.db") as c:

    c.execute("""
        CREATE TABLE IF NOT EXISTS daily_prices (
            symbol TEXT NOT NULL,
            trade_date TEXT NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume INTEGER,
            collected_at TEXT,
            PRIMARY KEY(symbol, trade_date)
        )
    """)

    for symbol in symbols:

        try:
            params = urllib.parse.urlencode({
                "function": "TIME_SERIES_DAILY",
                "symbol": symbol,
                "apikey": key
            })

            url = (
                "https://www.alphavantage.co/query?"
                + params
            )

            with urllib.request.urlopen(
                url, timeout=30
            ) as response:
                data = json.load(response)

            records = data.get("Time Series (Daily)")

            if not records:
                details = (
                    data.get("Information")
                    or data.get("Note")
                    or data.get("Error Message")
                    or "Unknown provider response"
                )

                print(
                    symbol,
                    str(details).replace(key, "[PRIVATE]")
                )

                if not successes:
                    break

                continue

            for date, values in records.items():
                c.execute("""
                    INSERT OR REPLACE INTO daily_prices
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    symbol,
                    date,
                    float(values["1. open"]),
                    float(values["2. high"]),
                    float(values["3. low"]),
                    float(values["4. close"]),
                    int(values["5. volume"]),
                    datetime.now(timezone.utc).isoformat()
                ))

            c.commit()
            successes += 1

            print(
                f"{symbol}: {len(records)} records collected."
            )

        except Exception as error:
            print(f"{symbol}: {type(error).__name__}")

print("Successful symbols:", successes)

if not successes:
    raise SystemExit("Check API access before continuing.")

print("JerryMarket collection complete.")
