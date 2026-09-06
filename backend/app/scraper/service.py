"""Scraping orchestration and query/filter helpers over scraped events."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import folium
import requests

from .client import BASE_URL, fetch_html
from .locations import fetch_event_location_data, parse_location_data
from .parser import extract_events_from_page, find_next_page_url
from .repository import load_events_from_db


def scrape_page(url):
    """Fetch and parse a single page, returning its list of events"""
    try:
        html = fetch_html(url)
        return extract_events_from_page(html, url)
    except requests.RequestException as e:
        print(f"Error scraping {url}: {e}")
        return []


def scrape_all_events(fetch_locations=True, workers=8, max_pages=None):
    """Scrape events across pages, optionally stopping after max_pages"""
    all_events = []
    current_url = BASE_URL
    page_count = 0

    while current_url:
        if max_pages is not None and page_count >= max_pages:
            break

        print(f"Scraping: {current_url}")
        html = fetch_html(current_url)

        events = extract_events_from_page(html, current_url)
        all_events.extend(events)
        page_count += 1

        current_url = find_next_page_url(html, current_url)

        # Be respectful - add delay
        time.sleep(1)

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


def create_all_events_map(db_path=None, output_file='all_events_map.html'):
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

            popup_html = f"""
            <div style='width: 200px'>
                <b>{event['name']}</b><br>
                <i>{event['date']}</i><br>
                Location: {point['lat']:.5f}, {point['lon']:.5f}<br>
                Elevation: {point['elevation']:.1f}m
            </div>
            """

            folium.Marker(
                location=[point['lat'], point['lon']],
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=event['name'],
                icon=folium.Icon(color=color, icon='info-sign')
            ).add_to(m)

        m.save(output_file)
        print(f"\nMap created: {output_file}")
        print(f"Events with location data: {events_with_location}/{len(events)}")

    except Exception as e:
        print(f"Error creating map: {e}")
