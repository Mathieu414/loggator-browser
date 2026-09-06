"""SQLite persistence for scraped events."""

import os
import sqlite3

from ..config import settings

DB_SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    event_url TEXT PRIMARY KEY,
    name TEXT,
    date TEXT,
    export_url TEXT,
    page_url TEXT,
    location_data TEXT
)
"""


def get_db_connection(db_path=None):
    """Open a connection to the events DB, creating the schema if needed"""
    conn = sqlite3.connect(db_path or settings.db_path)
    # WAL allows the API/frontend to read the DB concurrently with the
    # ingestion pipeline writing to it.
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(DB_SCHEMA)
    conn.commit()
    return conn


def save_events_to_db(events, db_path=None):
    """Upsert events into the SQLite DB, keyed on event_url so re-scraping
    overlapping pages updates existing rows instead of duplicating them."""
    if not events:
        print("No events to save")
        return

    db_path = db_path or settings.db_path
    conn = get_db_connection(db_path)
    before = conn.total_changes

    conn.executemany("""
        INSERT INTO events (event_url, name, date, export_url, page_url, location_data)
        VALUES (:event_url, :name, :date, :export_url, :page_url, :location_data)
        ON CONFLICT(event_url) DO UPDATE SET
            name=excluded.name,
            date=excluded.date,
            export_url=excluded.export_url,
            page_url=excluded.page_url,
            location_data=CASE WHEN excluded.location_data != '' THEN excluded.location_data ELSE events.location_data END
    """, [e for e in events if e.get('event_url')])

    conn.commit()
    changed = conn.total_changes - before
    conn.close()

    print(f"Saved {len(events)} events to {db_path} ({changed} rows inserted/updated)")


def load_events_from_db(db_path=None):
    """Load all events from the SQLite DB, most recently added/updated first"""
    db_path = db_path or settings.db_path
    if not os.path.exists(db_path):
        return []

    conn = get_db_connection(db_path)
    cursor = conn.execute("""
        SELECT name, date, event_url, export_url, page_url, location_data
        FROM events ORDER BY rowid DESC
    """)
    columns = [d[0] for d in cursor.description]
    events = [dict(zip(columns, row)) for row in cursor.fetchall()]
    conn.close()
    return events
