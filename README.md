# Loggator Private Events

Scrapes private orienteering events from [loggator.com](https://loggator.com/users/7/private_events)
into a SQLite DB, publishes them as a JSON snapshot, and serves them through a
SvelteKit frontend (search + interactive map) hosted on Cloudflare.

## How it fits together

```
GitHub Actions (daily)                          Cloudflare
┌────────────────────────────┐   wrangler    ┌──────────────┐        ┌─────────────────┐
│ scrape loggator.com        │   kv put      │  KV: events  │ ◀───── │ Worker (SvelteKit)│ ◀── browser
│ SQLite DB (Actions cache)  │ ───────────▶  │  (snapshot)  │  read  │ login + search/map │
│ export events.json         │               └──────────────┘        └─────────────────┘
└────────────────────────────┘
```

- **No server or database to host.** The scraper runs on a schedule, exports
  every event to one JSON file (~1 MB) and writes it to a Cloudflare KV key.
  The Worker loads that snapshot and filters/sorts/paginates in memory.
- **Auth:** one shared password (`APP_PASSWORD`). A correct password gets an
  HMAC-signed, 7-day cookie, verified on every request.

## Project layout

```
backend/app/scraper/  Scraper package + CLI (scrape, export JSON, map)
backend/app/config.py Scraper settings (reads the root .env)
src/scraper.py        Thin wrapper so `python src/scraper.py ...` keeps working
frontend/             SvelteKit app for Cloudflare Workers (search, map, login)
.github/workflows/    scrape.yml (scrape + publish), deploy.yml (deploy frontend)
```

## Requirements

- Python 3.10+ and [uv](https://docs.astral.sh/uv/)
- Node.js 22+ and npm (Wrangler's dependencies need a recent Node; 20.18.1+ also works)

## Local development

1. Install dependencies:
   ```bash
   uv sync
   cd frontend && npm install
   ```

2. Configure the scraper - copy `.env.example` to `.env` in the project root
   and set `LOGGATOR_USERNAME` / `LOGGATOR_PASSWORD`.

3. Get some data into the local DB and export a snapshot (from the project root):
   ```bash
   uv run python src/scraper.py --scrape --pages 3 --export-json events.json
   ```
   (or `--export-json events.json` alone to export an existing DB)

4. Configure the frontend's secrets - copy `frontend/.dev.vars.example` to
   `frontend/.dev.vars` and set `APP_PASSWORD` and `SESSION_SECRET`
   (`python -c "import secrets; print(secrets.token_hex(32))"`).

5. Load the snapshot into the local KV emulation and start the dev server
   (from `frontend/`):
   ```bash
   npm run seed:local
   npm run dev
   ```
   Open the URL Vite prints (default `http://localhost:5173`) and log in with
   `APP_PASSWORD`. Re-run `npm run seed:local` after exporting a new snapshot.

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

# Write the DB to a JSON snapshot for the frontend
uv run python src/scraper.py --export-json events.json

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

The JSON snapshot (`--export-json`) is `{ "generated_at": ..., "events": [...] }`,
with each event shaped like `EventOut` in `frontend/src/lib/types.ts` and the
location already parsed into `{ id, lat, lon, elevation, timestamp, speed }`.

## Deploying

One-time setup (needs a free Cloudflare account and `npx wrangler login`, run
from `frontend/`):

1. **Create the KV namespace** and paste its id into `frontend/wrangler.jsonc`
   (`kv_namespaces[0].id`):
   ```bash
   npx wrangler kv namespace create EVENTS
   ```
2. **Set the Worker secrets** (prompted for the value):
   ```bash
   npx wrangler secret put APP_PASSWORD
   npx wrangler secret put SESSION_SECRET
   ```
   These can only be set once the Worker exists, so deploy first:
   `npm run deploy`, then set them.
3. **Seed the first snapshot** from your local export:
   ```bash
   npx wrangler kv key put events --binding EVENTS --path ../events.json --remote
   ```
4. **Automate it with GitHub Actions** - in the repo's settings add:
   - secrets `CLOUDFLARE_API_TOKEN` (permissions: *Workers Scripts: Edit*,
     *Workers KV Storage: Edit*), `CLOUDFLARE_ACCOUNT_ID`,
     `LOGGATOR_USERNAME`, `LOGGATOR_PASSWORD`
   - variable `KV_NAMESPACE_ID` (the id from step 1)

   `scrape.yml` then scrapes daily (newest 5 pages, or everything when its DB
   cache is empty or you run it manually with **full** ticked) and publishes
   the snapshot. `deploy.yml` redeploys the frontend on pushes to
   `frontend/**`.

Consider adding a Cloudflare rate-limiting rule on `/login`: with a single
shared password there is no lockout.
