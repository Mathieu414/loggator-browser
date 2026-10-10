"""Export the events DB as a static JSON snapshot for the frontend.

The frontend has no backend to query: the scheduled scrape job publishes
this snapshot (to Cloudflare KV) and the frontend filters it in memory.
"""

import json
from datetime import datetime, timezone

from .locations import parse_location_data
from .repository import load_events_from_db


def build_snapshot(events):
    """Shape DB rows like the frontend's EventOut type, with the location
    CSV string already parsed. Row order is kept (most recently added first)
    so the frontend's stable date sort breaks ties the same way the API did."""
    return {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'events': [
            {
                'name': e['name'],
                'date': e['date'],
                'event_url': e['event_url'],
                'export_url': e['export_url'],
                'page_url': e['page_url'],
                'location': parse_location_data(e.get('location_data', '')),
            }
            for e in events
        ],
    }


def export_events_json(output_file, db_path=None):
    """Write all events in the DB to output_file as JSON. Returns the event
    count; writes nothing when the DB is empty so a bad run can't replace a
    good snapshot with an empty one."""
    events = load_events_from_db(db_path)
    if not events:
        print(f"No events found in {db_path}; nothing exported.")
        return 0

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(build_snapshot(events), f, ensure_ascii=False, separators=(',', ':'))

    print(f"Exported {len(events)} events to {output_file}")
    return len(events)
