from typing import Optional

from pydantic import BaseModel


class LocationPoint(BaseModel):
    id: str
    lat: float
    lon: float
    elevation: float
    timestamp: int
    speed: float


class EventOut(BaseModel):
    name: str
    date: str
    event_url: str
    export_url: str
    page_url: str
    location: Optional[LocationPoint] = None


class EventsPage(BaseModel):
    total: int
    page: int
    page_size: int
    events: list[EventOut]


class MapEventsOut(BaseModel):
    total_filtered: int
    events: list[EventOut]


class StatusOut(BaseModel):
    total_events: int
    db_last_modified: Optional[str] = None


class LoginRequest(BaseModel):
    password: str


class OkResponse(BaseModel):
    ok: bool = True


class LoginResponse(OkResponse):
    token: str
