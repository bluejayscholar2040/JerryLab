#!/data/data/com.termux/files/usr/bin/sh
cd "$HOME/JerryLab/JerryCyber" || exit 1
export PATH="/data/data/com.termux/files/usr/bin:$PATH"
mkdir -p logs
exec .venv/bin/python notify_reading.py --refresh >> logs/refresh.log 2>&1
