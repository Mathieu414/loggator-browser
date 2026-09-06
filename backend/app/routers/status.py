import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from ..auth import require_auth
from ..config import settings
from ..scraper import load_events_from_db
from ..schemas import StatusOut

router = APIRouter(prefix="/status", tags=["status"], dependencies=[Depends(require_auth)])


@router.get("", response_model=StatusOut)
def get_status():
    # TODO(phase 4): once the ingestion pipeline writes to an ingestion_runs
    # table, report the last run's timestamp/outcome from there instead of
    # the DB file's mtime.
    db_last_modified = None
    if os.path.exists(settings.db_path):
        db_last_modified = datetime.fromtimestamp(
            os.path.getmtime(settings.db_path), tz=timezone.utc
        ).isoformat()

    return StatusOut(
        total_events=len(load_events_from_db()),
        db_last_modified=db_last_modified,
    )
