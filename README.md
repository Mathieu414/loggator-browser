# Loggator Private Events

Scrapes private orienteering events from [loggator.com](https://loggator.com/users/7/private_events)
into a local SQLite DB, and serves them through a FastAPI backend and a
SvelteKit frontend (search + interactive map).

## Project layout

```
backend/    FastAPI app + scraper (backend/app/scraper/) - shared by the API,
            the CLI, and the future ingestion pipeline
frontend/   SvelteKit app (search page, map page, shared-password login)
src/        Legacy Streamlit UI - kept working during the migration, will be
            removed once the SvelteKit frontend has full parity
```

This project is mid-migration from a single Streamlit app to a
backend/frontend split with a scheduled ingestion pipeline. Scraping is
currently run by hand (see [Scraping](#scraping) below); a daily automated
pipeline and Docker Compose setup are still to come.

## Requirements

- Python 3.8+ and [uv](https://docs.astral.sh/uv/)
- Node.js 20+ and npm

## Setup

1. Install Python dependencies:
   ```bash
   uv sync
   ```

2. Configure the backend - copy `.env.example` to `.env` in the project root and fill in:
   ```bash
   cp .env.example .env
   ```
   - `LOGGATOR_USERNAME` / `LOGGATOR_PASSWORD` - your loggator.com credentials
   - `APP_PASSWORD` - the single shared password gating the frontend/API
   - `SESSION_SECRET` - signs login sessions; generate one with
     `python -c "import secrets; print(secrets.token_hex(32))"`
   - `DB_PATH`, `COOKIE_SECURE`, `CORS_ORIGINS` - sensible defaults are provided

3. Install frontend dependencies:
   ```bash
   cd frontend
   npm install
   ```

4. Configure the frontend - copy `frontend/.env.example` to `frontend/.env`:
   ```bash
   cp frontend/.env.example frontend/.env
   ```
   `API_BASE_URL` should point at wherever the backend runs (default `http://localhost:8000`).

## Running

Backend API (from the project root):
```bash
uv run uvicorn backend.app.main:app --reload --port 8000
```

Frontend (from `frontend/`):
```bash
npm run dev
```
Then open the URL Vite prints (default `http://localhost:5173`) and log in with `APP_PASSWORD`.

Legacy Streamlit UI (from the project root, still available during the migration):
```bash
uv run streamlit run src/ui.py
```

## Scraping

The scraper is a CLI on top of `backend/app/scraper/`, reading/writing the
SQLite DB at `DB_PATH` (default `private_events.db`):

```bash
# Scrape all pages, fetching GPS location data for each event
uv run python src/scraper.py --scrape

# Scrape without fetching locations (faster)
uv run python src/scraper.py --scrape --no-locations

# Incrementally re-scrape just the newest pages (existing events are updated, not duplicated)
uv run python src/scraper.py --scrape --pages 3

# Fetch location data for events already in the DB that are missing it
uv run python src/scraper.py --backfill-locations

# Search events already in the DB, without re-scraping
uv run python src/scraper.py --search "Paris"

# Generate a standalone HTML map of all events with location data
uv run python src/scraper.py --map

# Use a different DB file, and control location-fetch concurrency
uv run python src/scraper.py --scrape --db my_events.db --workers 16
```

Run `uv run python src/scraper.py --help` for the full flag list.

### Data model

Each scraped event is stored in the `events` table, keyed on `event_url`:

| column          | description                                              |
|-----------------|-----------------------------------------------------------|
| `event_url`     | link to the event page (primary key)                      |
| `name`          | event name                                                 |
| `date`          | event date/time as scraped                                 |
| `export_url`    | link to export the event data                              |
| `page_url`      | the listing page the event was found on                    |
| `location_data` | first GPS point: `id,lat,lon,elevation,timestamp,speed`    |

## API

With the backend running, interactive API docs are available at
`http://localhost:8000/docs`. All endpoints except `/auth/login` and
`/health` require a valid session cookie:

- `POST /auth/login`, `POST /auth/logout`
- `GET /events` - paginated search (`q`, `start_date`, `end_date`, `page`, `page_size`)
- `GET /events/map` - all events matching the filters that have GPS data
- `GET /status` - total event count and DB last-modified time
