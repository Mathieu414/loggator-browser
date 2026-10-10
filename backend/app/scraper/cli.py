#!/usr/bin/env python3
"""Command-line interface for the Loggator private events scraper."""

import argparse

from ..config import settings
from .export import export_events_json
from .repository import load_events_from_db, save_events_to_db
from .service import (
    create_all_events_map,
    fetch_locations_for_events,
    print_events,
    scrape_all_events,
    search_events,
)


def main():
    parser = argparse.ArgumentParser(description='Loggator Private Events Scraper')
    parser.add_argument('--scrape', action='store_true', help='Scrape events from website')
    parser.add_argument('--pages', type=int, default=None, help='Limit scraping to the first N pages (useful for incremental re-scraping of just the newest pages; existing events are updated, not duplicated)')
    parser.add_argument('--search', type=str, help='Search term for name or date')
    parser.add_argument('--db', type=str, default=settings.db_path, help='SQLite DB file to read/write')
    parser.add_argument('--map', action='store_true', help='Generate map of all events')
    parser.add_argument('--no-locations', action='store_true', help='Skip fetching location data when scraping')
    parser.add_argument('--workers', type=int, default=8, help='Number of worker threads for fetching location data (default: 8)')
    parser.add_argument('--backfill-locations', action='store_true', help='Fetch missing location data for events already in the DB, without re-scraping pages')
    parser.add_argument('--export-json', type=str, metavar='FILE', help='Write all events in the DB to FILE as a JSON snapshot for the frontend (runs after any scrape/backfill; exits non-zero if the DB is empty)')

    args = parser.parse_args()

    def export_if_requested():
        if args.export_json and not export_events_json(args.export_json, args.db):
            raise SystemExit(1)

    if args.backfill_locations:
        events = load_events_from_db(args.db)
        missing = [e for e in events if not e.get('location_data')]
        print(f"{len(missing)}/{len(events)} events missing location data")
        if missing:
            fetch_locations_for_events(missing, workers=args.workers)
            save_events_to_db(missing, args.db)
        export_if_requested()
        return

    if args.scrape:
        print("Starting Loggator private events scraper...")
        events = scrape_all_events(fetch_locations=not args.no_locations, workers=args.workers, max_pages=args.pages)
        print(f"Found {len(events)} events")
        save_events_to_db(events, args.db)
        print("Scraping complete!")

        if args.map:
            create_all_events_map(args.db)

        export_if_requested()

        if args.search:
            all_events = load_events_from_db(args.db)
            filtered = search_events(all_events, args.search)
            print(f"\nFound {len(filtered)} events matching '{args.search}':")
            print_events(filtered)
    elif args.map or args.export_json:
        if args.map:
            create_all_events_map(args.db)
        export_if_requested()
    else:
        events = load_events_from_db(args.db)

        if not events:
            print(f"No events found in {args.db}. Use --scrape to create it.")
            return

        if args.search:
            filtered = search_events(events, args.search)
            print(f"Found {len(filtered)} events matching '{args.search}':")
            print_events(filtered)
        else:
            print(f"Loaded {len(events)} events from {args.db}")
            print("Use --search to filter events or --map to generate a map")


if __name__ == "__main__":
    main()
