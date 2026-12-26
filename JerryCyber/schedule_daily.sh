#!/data/data/com.termux/files/usr/bin/sh
command -v termux-job-scheduler >/dev/null || exit 1
termux-job-scheduler --script "$HOME/JerryLab/JerryCyber/run_daily.sh" --job-id 62025 --period-ms 86400000 --network unmetered --persisted true
