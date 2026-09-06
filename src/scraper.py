#!/usr/bin/env python3
"""
Loggator Private Events Scraper

Scrapes private events from https://loggator.com/users/7/private_events
"""

import requests
from bs4 import BeautifulSoup
import time
import argparse
import folium
import sqlite3
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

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

BASE_URL = "https://loggator.com/users/7/private_events"
USERNAME = "7"  # User ID
PASSWORD = "Paris2024"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

def scrape_page(url):
    """Scrape a single page and return list of events"""
    try:
        response = requests.get(url, auth=(USERNAME, PASSWORD), headers=HEADERS)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        events = []

        # Find all table rows that contain event data
        # The events are in table rows with td
        table = soup.find('table')
        if table:
            rows = table.find_all('tr')
            for row in rows:
                cols = row.find_all('td')
                if len(cols) == 4:  # Data rows have 4 td
                    event_link = cols[1].find('a')
                    name = event_link.get_text(strip=True) if event_link else ''
                    event_url = event_link['href'] if event_link else ''
                    date_elem = cols[2].find('time')
                    date = date_elem.get_text(strip=True) if date_elem else ''
                    export_links = cols[3].find_all('a')
                    export_url = export_links[1]['href'] if len(export_links) > 1 else ''

                    if name:  # Valid event
                        events.append({
                            'name': name,
                            'date': date,
                            'event_url': event_url,
                            'export_url': export_url,
                            'page_url': url,  # The page where this event was found
                            'location_data': ''
                        })

        return events

    except requests.RequestException as e:
        print(f"Error scraping {url}: {e}")
        return []

def get_next_page_url(soup, current_url):
    """Find the next page URL from pagination"""
    # Look for "Next" link
    next_link = soup.find('a', string='Next ›') or soup.find('a', string='Next')
    if next_link and next_link.get('href'):
        return f"https://loggator.com{next_link['href']}"

    # Alternative: look for pagination links
    pagination = soup.find('div', class_='pagination') or soup.find_all('a', href=lambda x: x and 'page=' in x)
    if pagination:
        for link in pagination:
            if 'Next' in link.get_text():
                href = link.get('href')
                if href.startswith('/'):
                    return f"https://loggator.com{href}"
                elif href.startswith('http'):
                    return href

    return None

def scrape_all_events(fetch_locations=True, workers=8, max_pages=None):
    """Scrape events across pages, optionally stopping after max_pages"""
    all_events = []
    current_url = BASE_URL
    page_count = 0

    while current_url:
        if max_pages is not None and page_count >= max_pages:
            break

        print(f"Scraping: {current_url}")
        response = requests.get(current_url, auth=(USERNAME, PASSWORD), headers=HEADERS)
        soup = BeautifulSoup(response.text, 'html.parser')

        events = scrape_page(current_url)
        all_events.extend(events)
        page_count += 1

        # Find next page
        current_url = get_next_page_url(soup, current_url)

        # Be respectful - add delay
        time.sleep(1)

    # Fetch location data for each event, in parallel via worker threads
    if fetch_locations:
        fetch_locations_for_events(all_events, workers=workers)

    return all_events

def fetch_locations_for_events(events, workers=8):
    """Fetch location data for a list of events concurrently using a thread pool"""
    print(f"\nFetching location data for {len(events)} events with {workers} workers...")

    print_lock = threading.Lock()
    done_count = 0

    def worker(event):
        nonlocal done_count
        location_data = fetch_event_location_data(event['event_url'])
        with print_lock:
            done_count += 1
            print(f"  [{done_count}/{len(events)}] {event['name']}")
        return location_data

    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_to_event = {executor.submit(worker, event): event for event in events}
        for future in as_completed(future_to_event):
            event = future_to_event[future]
            event['location_data'] = future.result()

    return events

def get_db_connection(db_path):
    """Open a connection to the events DB, creating the schema if needed"""
    conn = sqlite3.connect(db_path)
    conn.execute(DB_SCHEMA)
    conn.commit()
    return conn

def save_events_to_db(events, db_path='private_events.db'):
    """Upsert events into the SQLite DB, keyed on event_url so re-scraping
    overlapping pages updates existing rows instead of duplicating them."""
    if not events:
        print("No events to save")
        return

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

def load_events_from_db(db_path='private_events.db'):
    """Load all events from the SQLite DB, most recently added/updated first"""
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

def fetch_event_location_data(event_url):
    """Fetch first GPS point from points.json endpoint for an event"""
    if not event_url:
        return ''
    
    try:
        # Event URL is the last path segment, e.g. http://events.loggator.com/UYPvfw
        # (also handles the older /events/UYPvfw form)
        event_id = event_url.rstrip('/').rsplit('/', 1)[-1]
        if not event_id:
            return ''

        points_url = f"https://events.loggator.com/api/events/{event_id}/points.json"

        response = requests.get(points_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        data = response.json()

        # Extract only the first point from the data string
        data_string = data.get('data', '')
        if data_string:
            # Data format: "id,lat,lon,elevation,timestamp,speed;..."
            first_point = data_string.split(';')[0]
            return first_point
        return ''
    except Exception as e:
        print(f"Error fetching location data for {event_url}: {e}")
        return ''

def parse_location_data(data_string):
    """Parse single location point string into structured format"""
    if not data_string:
        return None
    
    try:
        # Data format: "id,lat,lon,elevation,timestamp,speed"
        parts = data_string.split(',')
        if len(parts) >= 6:
            return {
                'id': parts[0],
                'lat': float(parts[1]),
                'lon': float(parts[2]),
                'elevation': float(parts[3]),
                'timestamp': int(parts[4]),
                'speed': float(parts[5])
            }
    except (ValueError, IndexError):
        pass

    return None

def parse_event_date(event):
    """Parse an event's date string into a date object, or None if unparseable"""
    try:
        return datetime.strptime(event['date'], '%Y-%m-%d %H:%M:%S').date()
    except (ValueError, KeyError, TypeError):
        return None

def filter_by_date(event, start_date, end_date):
    """Keep events with no/invalid date, or whose date falls in [start_date, end_date]"""
    event_date = parse_event_date(event)
    if event_date is None:
        return True
    if start_date and event_date < start_date:
        return False
    if end_date and event_date > end_date:
        return False
    return True

def create_all_events_map(db_path='private_events.db', output_file='all_events_map.html'):
    """Create a map with all events from the DB"""
    try:
        events = load_events_from_db(db_path)

        if not events:
            print(f"No events found in {db_path}. Run --scrape first.")
            return

        # Create a map centered on France (average location of events)
        m = folium.Map(location=[46.2, 2.2], zoom_start=6)
        
        events_with_location = 0
        colors = ['red', 'blue', 'green', 'purple', 'orange', 'darkred', 'lightred', 'beige', 'darkblue', 'darkgreen']
        
        for idx, event in enumerate(events):
            location_data = event.get('location_data', '')
            if not location_data:
                continue
            
            point = parse_location_data(location_data)
            if not point:
                continue
            
            events_with_location += 1
            color = colors[idx % len(colors)]
            
            # Create popup with event info
            popup_html = f"""
            <div style='width: 200px'>
                <b>{event['name']}</b><br>
                <i>{event['date']}</i><br>
                Location: {point['lat']:.5f}, {point['lon']:.5f}<br>
                Elevation: {point['elevation']:.1f}m
            </div>
            """
            
            # Add marker at event location
            folium.Marker(
                location=[point['lat'], point['lon']],
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=event['name'],
                icon=folium.Icon(color=color, icon='info-sign')
            ).add_to(m)
        
        # Save map
        m.save(output_file)
        print(f"\nMap created: {output_file}")
        print(f"Events with location data: {events_with_location}/{len(events)}")
        
    except Exception as e:
        print(f"Error creating map: {e}")

def search_events(events, query):
    """Search events by name or date"""
    if not query:
        return events
    
    query_lower = query.lower()
    return [event for event in events 
            if query_lower in event['name'].lower() or query_lower in event['date']]

def print_events(events):
    """Print events with links"""
    for event in events:
        print(f"Name: {event['name']}")
        print(f"Date: {event['date']}")
        print(f"Event Link: {event['event_url']}")
        print(f"Export Link: https://loggator.com{event['export_url']}")
        print(f"Page: {event['page_url']}")
        print("-" * 50)

def main():
    parser = argparse.ArgumentParser(description='Loggator Private Events Scraper')
    parser.add_argument('--scrape', action='store_true', help='Scrape events from website')
    parser.add_argument('--pages', type=int, default=None, help='Limit scraping to the first N pages (useful for incremental re-scraping of just the newest pages; existing events are updated, not duplicated)')
    parser.add_argument('--search', type=str, help='Search term for name or date')
    parser.add_argument('--db', type=str, default='private_events.db', help='SQLite DB file to read/write')
    parser.add_argument('--map', action='store_true', help='Generate map of all events')
    parser.add_argument('--no-locations', action='store_true', help='Skip fetching location data when scraping')
    parser.add_argument('--workers', type=int, default=8, help='Number of worker threads for fetching location data (default: 8)')
    parser.add_argument('--backfill-locations', action='store_true', help='Fetch missing location data for events already in the DB, without re-scraping pages')

    args = parser.parse_args()

    if args.backfill_locations:
        events = load_events_from_db(args.db)
        missing = [e for e in events if not e.get('location_data')]
        print(f"{len(missing)}/{len(events)} events missing location data")
        if missing:
            fetch_locations_for_events(missing, workers=args.workers)
            save_events_to_db(missing, args.db)
        return

    if args.scrape:
        print("Starting Loggator private events scraper...")
        events = scrape_all_events(fetch_locations=not args.no_locations, workers=args.workers, max_pages=args.pages)
        print(f"Found {len(events)} events")
        save_events_to_db(events, args.db)
        print("Scraping complete!")

        if args.map:
            create_all_events_map(args.db)

        if args.search:
            all_events = load_events_from_db(args.db)
            filtered = search_events(all_events, args.search)
            print(f"\nFound {len(filtered)} events matching '{args.search}':")
            print_events(filtered)
    elif args.map:
        create_all_events_map(args.db)
    else:
        # Load from DB and search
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