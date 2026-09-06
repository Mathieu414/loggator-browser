from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query

from ..auth import require_auth
from ..scraper import filter_by_date, load_events_from_db, parse_event_date, parse_location_data, search_events
from ..schemas import EventOut, EventsPage, MapEventsOut

router = APIRouter(prefix="/events", tags=["events"], dependencies=[Depends(require_auth)])


def _serialize_event(event: dict) -> EventOut:
    return EventOut(
        name=event["name"],
        date=event["date"],
        event_url=event["event_url"],
        export_url=event["export_url"],
        page_url=event["page_url"],
        location=parse_location_data(event.get("location_data", "")),
    )


def _filtered_events(q: Optional[str], start_date: Optional[date], end_date: Optional[date]) -> list[dict]:
    events = load_events_from_db()

    if q:
        events = search_events(events, q)
    if start_date or end_date:
        events = [e for e in events if filter_by_date(e, start_date, end_date)]

    return sorted(events, key=lambda e: parse_event_date(e) or date.min, reverse=True)


@router.get("", response_model=EventsPage)
def list_events(
    q: Optional[str] = Query(default=None, description="Search term for name or date"),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    events = _filtered_events(q, start_date, end_date)

    start = (page - 1) * page_size
    page_events = events[start:start + page_size]

    return EventsPage(
        total=len(events),
        page=page,
        page_size=page_size,
        events=[_serialize_event(e) for e in page_events],
    )


@router.get("/map", response_model=MapEventsOut)
def map_events(
    q: Optional[str] = Query(default=None, description="Search term for name or date"),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    """All events matching the filters that have GPS location data - unpaginated, for the map view."""
    events = _filtered_events(q, start_date, end_date)
    with_location = [e for e in events if e.get("location_data")]

    return MapEventsOut(
        total_filtered=len(events),
        events=[_serialize_event(e) for e in with_location],
    )
