"""Fetching and parsing GPS location data for events."""

import requests

from .client import HEADERS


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
