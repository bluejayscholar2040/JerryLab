import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("assets.db")

with sqlite3.connect(DB) as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_tag TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL,
            manufacturer TEXT,
            model TEXT,
            serial_number TEXT,
            assigned_to TEXT,
            department TEXT,
            location TEXT,
            status TEXT NOT NULL DEFAULT 'Available'
                CHECK(status IN (
                    'Available',
                    'Assigned',
                    'Maintenance',
                    'Retired'
                )),
            condition TEXT,
            purchase_date TEXT,
            warranty_expiration TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

print("JerryAssets database initialized successfully.")
