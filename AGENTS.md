# AGENTS.md

Guidance for AI coding agents working in this repository. See [README.md](README.md) for user-facing setup and usage.

## What this project is

Loggator Private Events scrapes private orienteering events from loggator.com into SQLite, exports them as a JSON snapshot published to Cloudflare KV, and serves them through a SvelteKit frontend on Cloudflare Workers (search page + interactive Leaflet map). There is no always-on server.

The earlier FastAPI backend and Streamlit UI have been removed; the Python side is now only the scraper and its CLI.

## Layout

```
backend/app/scraper/   scraping package, used by the CLI and the scrape workflow
  client.py            HTTP fetch / login against loggator.com
  parser.py            HTML -> events, pagination
  locations.py         GPS location fetch/parse
  repository.py        SQLite schema + upsert/load
  service.py           scrape orchestration, search/filter helpers, folium map
  export.py            DB -> JSON snapshot for the frontend (--export-json)
  cli.py               argparse CLI
backend/app/config.py  scraper settings (pydantic-settings, reads root .env)
frontend/              SvelteKit 2 + Svelte 5 + TypeScript (adapter-cloudflare, Workers)
  wrangler.jsonc       Worker config + EVENTS KV binding
  src/hooks.server.ts  verifies the session cookie, redirects to /login
  src/lib/server/session.ts  HMAC session cookie + password check (Web Crypto)
  src/lib/server/events.ts   loads the KV snapshot; filter/sort/paginate in memory
  src/routes/(app)/    protected pages: search (/) and map (/map)
  src/routes/login|logout
.github/workflows/     scrape.yml (daily scrape + KV publish), deploy.yml (Worker deploy)
src/scraper.py         thin CLI shim over backend/app/scraper/cli.py
```

## Commands

Python (from repo root, uses [uv](https://docs.astral.sh/uv/)):

```bash
uv sync                                                # install deps
uv run python src/scraper.py --scrape                  # scrape (see --help for flags)
uv run python src/scraper.py --export-json events.json # DB -> snapshot for the frontend
```

Frontend (from `frontend/`):

```bash
npm install
npm run seed:local # load ../events.json into the local KV emulation
npm run dev        # http://localhost:5173 (needs frontend/.dev.vars)
npm run check      # svelte-check / type check
npm run build
npm run deploy     # build + wrangler deploy
```

There is no automated test suite or linter configured. Verify changes by running `npm run check` and `npm run build` for frontend work, and by exercising the CLI for scraper work. To exercise the Worker end to end, build and run `npx wrangler dev --var APP_PASSWORD:x --var SESSION_SECRET:y` after `npm run seed:local`. Stop it before rebuilding - on Windows the running dev server locks `.svelte-kit/cloudflare`.

## Architecture notes

- **Snapshot architecture.** `scrape.yml` runs the CLI (`--scrape --export-json events.json`) and writes the result to the KV key `events` (binding `EVENTS`). The Worker reads that key per request (`getSnapshot`, memoised on `locals`, 60 s KV edge cache). Nothing but the scrape job writes it. The snapshot is ~1 MB / ~2.5k events, so in-memory filtering is fine; revisit if it approaches KV's 25 MB value limit.
- **Snapshot shape.** `{generated_at, events: EventOut[]}` - produced by [backend/app/scraper/export.py](backend/app/scraper/export.py), consumed via the types in [frontend/src/lib/types.ts](frontend/src/lib/types.ts). Change both together. Row order is DB order (newest-added first); the frontend sort is stable on date, so it is the tiebreaker.
- **Query logic lives in the frontend.** [frontend/src/lib/server/events.ts](frontend/src/lib/server/events.ts) is a port of the old `routers/events.py` + `service.py` helpers (search on name/date, date range keeping undated events, newest-first sort). It was checked for exact parity against the Python on the real data - including dates like `0019-01-19`, so don't use `Date.UTC` for them.
- **Auth model.** One shared `APP_PASSWORD`; login sets an HMAC-SHA256 cookie `loggator_session` = `<expiry>.<signature>` (7 days) signed with `SESSION_SECRET`. There is no session store; `hooks.server.ts` verifies signature and expiry on every request and fails closed (500) if either secret is unset. All of this is in [frontend/src/lib/server/session.ts](frontend/src/lib/server/session.ts) and uses Web Crypto only (Workers runtime).
- **DB persistence in CI.** The scrape workflow keeps `private_events.db` in the Actions cache between runs. With no cached DB it must do a full scrape, otherwise the export would be a partial snapshot that overwrites the published one.
- **Shared code.** The scraper package is imported by the CLI and `src/scraper.py`. `src/scraper.py` is only a thin wrapper - put logic in `backend/app/scraper/`.

## Configuration

- Scraper reads the root `.env` (template: `.env.example`): `LOGGATOR_USERNAME`, `LOGGATOR_PASSWORD`, `DB_PATH`.
- Frontend dev reads `frontend/.dev.vars` (template: `frontend/.dev.vars.example`): `APP_PASSWORD`, `SESSION_SECRET`. In production these are Worker secrets (`wrangler secret put`).
- KV namespace id: `frontend/wrangler.jsonc`. GitHub Actions needs secrets `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `LOGGATOR_USERNAME`, `LOGGATOR_PASSWORD` and variable `KV_NAMESPACE_ID`.
- Wrangler is locked to a 4.x that works on Node >= 20.18.1; newer wrangler needs Node 22. `wrangler.jsonc`'s `compatibility_date` must not be newer than the installed workerd supports.

## Conventions and guardrails

- **Never read, print, commit, or modify `.env` / `frontend/.env` / `frontend/.dev.vars`** — they hold real credentials. Add new settings to `.env.example` / `.dev.vars.example` (and `config.py` for the scraper) instead.
- `private_events.db`, `private_events.csv`, `events.json`, and `all_events_map.html` are generated local data and are git-ignored; don't commit them.
- Python style: type hints on new code, small modules, docstrings on modules/public functions, relative imports within `backend/app`.
- Frontend style: TypeScript, Svelte 5, tab indentation, server-only code under `src/lib/server/`. Data loading belongs in `+page.server.ts` / `+layout.server.ts` using `getSnapshot` and the helpers in `lib/server/events.ts`. Anything that needs Workers bindings or secrets goes through `platform.env` (typed in `app.d.ts`).
- When changing what the frontend consumes, update `backend/app/scraper/export.py` (snapshot), `frontend/src/lib/types.ts`, and the data-model section of the README.
- Scraping hits a third-party site: keep concurrency modest (CLI `--workers`), don't add aggressive retry loops, and avoid running full scrapes unless asked.
- CI runs the scraper on Python 3.12; `pyproject.toml` still declares `requires-python >=3.8` - bump it if you use newer syntax.
- `.github/copilot-instructions.md` is an unfilled scaffolding checklist, not project guidance.
