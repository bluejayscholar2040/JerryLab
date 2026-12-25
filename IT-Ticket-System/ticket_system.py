import sqlite3
from pathlib import Path

DB_NAME = Path(__file__).with_name("tickets.db")

def initialize_database():
    with sqlite3.connect(DB_NAME) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                priority TEXT NOT NULL
                    CHECK(priority IN ('Low', 'Medium', 'High', 'Critical')),
                status TEXT NOT NULL DEFAULT 'Open'
                    CHECK(status IN ('Open', 'In Progress', 'Resolved')),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                resolved_at DATETIME
            )
        """)

    print("Database initialized successfully.")

if __name__ == "__main__":
    initialize_database()

def create_ticket(title, description, priority):
    title = title.strip()
    description = description.strip()
    priority = priority.strip().title()

    if not title or not description:
        raise ValueError("Title and description are required.")

    if priority not in ("Low", "Medium", "High", "Critical"):
        raise ValueError("Invalid priority.")

    with sqlite3.connect(DB_NAME) as connection:
        cursor = connection.execute("""
            INSERT INTO tickets (title, description, priority)
            VALUES (?, ?, ?)
        """, (title, description, priority))

        ticket_id = cursor.lastrowid

    print(f"Ticket #{ticket_id} created successfully.")
    return ticket_id

def display_tickets(tickets):
    if not tickets:
        print("No tickets found.")
        return

    for ticket in tickets:
        ticket_id, title, priority, status = ticket

        print(f"Ticket ID: {ticket_id}")
        print(f"Title: {title}")
        print(f"Priority: {priority}")
        print(f"Status: {status}")
        print("-" * 40)


def list_tickets():
    with sqlite3.connect(DB_NAME) as connection:
        tickets = connection.execute("""
            SELECT id, title, priority, status
            FROM tickets
            ORDER BY id
        """).fetchall()

    display_tickets(tickets)


def search_tickets(keyword):
    pattern = f"%{keyword}%"

    with sqlite3.connect(DB_NAME) as connection:
        tickets = connection.execute("""
            SELECT id, title, priority, status
            FROM tickets
            WHERE title LIKE ? OR description LIKE ?
            ORDER BY id
        """, (pattern, pattern)).fetchall()

    display_tickets(tickets)

def update_ticket_status(ticket_id, status):
    status = status.strip().title()

    if status not in ("Open", "In Progress", "Resolved"):
        raise ValueError("Invalid ticket status.")

    with sqlite3.connect(DB_NAME) as connection:
        cursor = connection.execute("""
            UPDATE tickets
            SET status = ?,
                resolved_at = CASE
                    WHEN ? = 'Resolved'
                    THEN COALESCE(resolved_at, CURRENT_TIMESTAMP)
                    ELSE NULL
                END
            WHERE id = ?
        """, (status, status, ticket_id))

        updated = cursor.rowcount > 0

    if updated:
        print(f"Ticket #{ticket_id} updated to {status}.")
    else:
        print(f"Ticket #{ticket_id} not found.")
    return updated

def generate_report():
    with sqlite3.connect(DB_NAME) as connection:
        total = connection.execute(
            "SELECT COUNT(*) FROM tickets"
        ).fetchone()[0]

        status_counts = dict(connection.execute("""
            SELECT status, COUNT(*)
            FROM tickets
            GROUP BY status
        """).fetchall())

        priority_counts = dict(connection.execute("""
            SELECT priority, COUNT(*)
            FROM tickets
            GROUP BY priority
        """).fetchall())

    resolved = status_counts.get("Resolved", 0)
    rate = (resolved / total * 100) if total else 0

    lines = [
        "JerryLab IT Support Analytics",
        "=" * 40,
        f"Total Tickets: {total}",
        f"Open: {status_counts.get('Open', 0)}",
        f"In Progress: {status_counts.get('In Progress', 0)}",
        f"Resolved: {resolved}",
        f"Resolution Rate: {rate:.2f}%",
        "",
        "Tickets by Priority"
    ]

    for priority in ("Critical", "High", "Medium", "Low"):
        lines.append(
            f"{priority}: {priority_counts.get(priority, 0)}"
        )

    report = "\n".join(lines)
    print(report)

    report_dir = DB_NAME.parent / "reports"
    report_dir.mkdir(exist_ok=True)

    report_file = report_dir / "ticket-summary.txt"
    report_file.write_text(report + "\n", encoding="utf-8")

    print(f"\nReport saved to: {report_file}")
