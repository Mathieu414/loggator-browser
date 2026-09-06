#!/usr/bin/env python3
"""CLI entry point for the Loggator scraper.

The actual implementation now lives in backend/app/scraper/ so it can be
shared with the API and the ingestion pipeline. This wrapper keeps the
documented `uv run python src/scraper.py ...` commands working.
"""

from backend.app.scraper.cli import main

if __name__ == "__main__":
    main()
