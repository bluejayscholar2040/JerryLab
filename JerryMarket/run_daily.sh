#!/data/data/com.termux/files/usr/bin/sh
cd "$HOME/JerryLab/JerryMarket" || exit 1
export PATH="/data/data/com.termux/files/usr/bin:$PATH"
mkdir -p logs
exec .venv/bin/python update_market.py >> logs/market.log 2>&1
