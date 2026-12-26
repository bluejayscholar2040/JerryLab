import sqlite3
from pathlib import Path
from contextlib import closing
from flask import Flask, request, render_template_string

app = Flask(__name__)
BASE = Path(__file__).resolve().parent

def has_data(file):
    if not file.exists():
        return False
    try:
        with closing(sqlite3.connect(file)) as c:
            return c.execute(
                "SELECT COUNT(*) FROM daily_prices"
            ).fetchone()[0] > 0
    except sqlite3.Error:
        return False

if has_data(BASE / "market.db"):
    DB_NAME = BASE / "market.db"
    MODE = "Personal Watchlist"
else:
    DB_NAME = BASE / "demo_market.db"
    MODE = "Demonstration"

@app.get("/")
def dashboard():

    with closing(sqlite3.connect(DB_NAME)) as c:

        symbols = [
            row[0] for row in c.execute("""
                SELECT DISTINCT symbol
                FROM daily_prices
                ORDER BY symbol
            """)
        ]

        if not symbols:
            return "No market records available.", 503

        symbol = request.args.get("symbol", symbols[0])

        if symbol not in symbols:
            symbol = symbols[0]

        history = c.execute("""
            SELECT trade_date, close
            FROM daily_prices
            WHERE symbol = ?
            ORDER BY trade_date
        """, (symbol,)).fetchall()

    prices = [row[1] for row in history]
    latest = prices[-1]

    change = (
        (latest / prices[-2] - 1) * 100
        if len(prices) >= 2 and prices[-2]
        else None
    )

    ma20 = (
        sum(prices[-20:]) / 20
        if len(prices) >= 20 else None
    )

    ma50 = (
        sum(prices[-50:]) / 50
        if len(prices) >= 50 else None
    )

    chart_prices = prices[-60:]
    low = min(chart_prices)
    high = max(chart_prices)
    spread = high - low or 1

    points = []

    for i, value in enumerate(chart_prices):
        x = 10 + i * 600 / max(len(chart_prices)-1, 1)
        y = 200 - (value-low) * 180 / spread
        points.append(f"{x:.2f},{y:.2f}")

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
    <meta name="viewport"
          content="width=device-width, initial-scale=1">
    <title>JerryMarket Intelligence</title>
    <style>
    body {
        background:#0b1220;
        color:#e2e8f0;
        font-family:Arial,sans-serif;
        padding:20px;
    }
    main {
        max-width:900px;
        margin:auto;
    }
    h1 {color:#4ade80}
    .card {
        background:#122033;
        padding:20px;
        border-radius:12px;
        margin-bottom:16px;
    }
    select,button {
        padding:12px;
        border-radius:8px;
        font-size:16px;
    }
    button {
        background:#4ade80;
        border:0;
    }
    svg {
        width:100%;
        height:auto;
    }
    </style>
    </head>
    <body>
    <main>
<p><a href="/news">Market News</a></p>
<p><a href="/alerts">Price Alerts</a></p><p><a href="/briefing">Daily Market Briefing</a></p>

    <h1>JerryMarket Intelligence</h1>
    <p>Mode: {{ mode }}</p>
    <p>Historical market data</p>

    <form method="get">
        <select name="symbol">
        {% for ticker in symbols %}
        <option value="{{ ticker }}"
        {% if ticker == symbol %}selected{% endif %}>
            {{ ticker }}
        </option>
        {% endfor %}
        </select>
        <button>View Stock</button>
    </form>

    <div class="card">
        <h2>{{ symbol }}</h2>
        <h1>${{ "%.2f"|format(latest) }}</h1>
        <p>Trading date: {{ date }}</p>
        <p>Historical records: {{ count }}</p>

        <h3>Daily Change</h3>
        <p>
        {% if change is not none %}
            {{ "%+.2f"|format(change) }}%
        {% else %}
            Not available
        {% endif %}
        </p>
    </div>

    <div class="card">
        <h2>Historical Price Chart</h2>
        <p>Highest displayed close: ${{ "%.2f"|format(high) }}</p>
        <svg viewBox="0 0 620 220">
            {% for y in [20,65,110,155,200] %}
            <line x1="10" x2="610"
                  y1="{{ y }}" y2="{{ y }}"
                  stroke="#334155"/>
            {% endfor %}

            <polyline points="{{ points }}"
                fill="none"
                stroke="#4ade80"
                stroke-width="3"/>
        </svg>
        <p>Lowest displayed close: ${{ "%.2f"|format(low) }}</p>
    </div>

    <div class="card">
        <h2>Technical Indicators</h2>
        <p>20-day moving average:
            {{ "$%.2f"|format(ma20) if ma20 is not none else "N/A" }}
        </p>
        <p>50-day moving average:
            {{ "$%.2f"|format(ma50) if ma50 is not none else "N/A" }}
        </p>
    </div>

    <small>
        Historical closing prices.
        Not real-time market data.
    </small>

    </main>
    </body>
    </html>
    """,
    mode=MODE,
    symbols=symbols,
    symbol=symbol,
    latest=latest,
    date=history[-1][0],
    count=len(history),
    change=change,
    ma20=ma20,
    ma50=ma50,
    points=" ".join(points),
    low=low,
    high=high)

from alerts import alerts_bp
app.register_blueprint(alerts_bp)

from market_news import news_bp
app.register_blueprint(news_bp)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8003)
