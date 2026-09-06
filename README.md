# Loggator Private Events Scraper

A Python web scraper for extracting private orienteering events from [loggator.com](https://loggator.com/users/7/private_events).

## Features

- Logs in with provided credentials
- Scrapes all private events across multiple pages
- Extracts event details: sport, name, location, date, links, organizer
- **Fetches GPS location (first point)** for each event from the Loggator API
- Saves data to CSV format
- **Generates interactive maps** showing all events as markers
- Respectful scraping with delays between requests

## Requirements

- Python 3.8+
- uv package manager

## Installation

1. Install uv if not already installed:
   ```bash
   pip install uv
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

## Usage

### Scrape events with location data:
```bash
uv run python src/scraper.py --scrape
```

This will:
1. Scrape all events from the website
2. Fetch GPS location (first point) for each event
3. Save everything to `private_events.csv`

### Generate a map with all events:
```bash
uv run python src/scraper.py --map
```

This creates `all_events_map.html` showing all events on an interactive map as colored markers.

### Scrape and generate map in one command:
```bash
uv run python src/scraper.py --scrape --map
```

### Skip location data (faster scraping):
```bash
uv run python src/scraper.py --scrape --no-locations
```

### Search events (requires CSV to exist):
```bash
uv run python src/scraper.py --search "Paris"
```

### Scrape and search in one command:
```bash
uv run python src/scraper.py --scrape --search "2025-12"
```

### Specify custom CSV file:
```bash
uv run python src/scraper.py --scrape --csv my_events.csv --search "sprint"
```

## Configuration

The scraper is configured to login with:
- Username: 7
- Password: Paris2024

Modify these in the script if needed.

## Output

The scraper generates a CSV file with the following columns:
- sport (from icon alt text)
- name (event name)
- location (empty for private events)
- date
- event_url (link to the event page)
- export_url (link to export the event data)
- page_url (the page where the event was found)
- organizer (empty for private events)
- **location_data** (first GPS point: id,lat,lon,elevation,timestamp,speed)

### Map Output

Running with `--map` generates `all_events_map.html` which displays:
- All events as colored markers on an interactive map
- Event location at the starting point
- Click on markers to see event details (name, date, sport, coordinates, elevation)
- Different colors for different events for easy visual distinction

## UI Tool

Launch the interactive search UI:
```bash
uv run streamlit run src/ui.py
```

This opens a web interface where you can:
- Search events by name, location, or date
- Filter by date range
- View event details with direct links
- **View interactive maps** showing the route/track for each event
- Download the full CSV dataset

### Map Visualization

The UI automatically fetches location data from the Loggator API (`points.json` endpoint) and displays an interactive map for each event showing:
- The complete route as a blue line
- Start point (green marker)
- End point (red marker)
- Route statistics (number of GPS points)

The location data includes coordinates (latitude/longitude), elevation, timestamps, and speed for each point along the route.