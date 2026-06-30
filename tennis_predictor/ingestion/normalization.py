"""Normalization layer from provider models to canonical ingestion records."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from tennis_predictor.providers.types import ProviderMatch


class NormalizedMatch(BaseModel):
    source_name: str
    source_event_id: str
    first_player_name: str | None
    second_player_name: str | None
    tournament_name: str | None
    surface: str | None
    scheduled_at: datetime | None
    status: str | None


def normalize_provider_match(source_name: str, match: ProviderMatch, raw_payload: dict | None = None) -> NormalizedMatch:
    """Normalize a provider match into canonical fields.

    Notes:
    - surface is not explicitly available in documented `get_fixtures` payloads.
      TODO: map surface when provider adds an explicit surface field or endpoint.
    """

    first_player_name = _normalize_name(match.first_player)
    second_player_name = _normalize_name(match.second_player)
    tournament_name = _normalize_name(match.tournament_name)
    scheduled_at = _parse_scheduled_at(match.event_date, match.event_time)
    status = _normalize_status(match.event_status, match.event_live)

    return NormalizedMatch(
        source_name=source_name,
        source_event_id=str(match.source_event_id),
        first_player_name=first_player_name,
        second_player_name=second_player_name,
        tournament_name=tournament_name,
        surface=_extract_surface(raw_payload),
        scheduled_at=scheduled_at,
        status=status,
    )


def _normalize_name(name: str | None) -> str | None:
    if name is None:
        return None
    value = " ".join(name.split()).strip()
    return value or None


def _parse_scheduled_at(event_date: str, event_time: str) -> datetime | None:
    try:
        naive_local = datetime.strptime(f"{event_date} {event_time}", "%Y-%m-%d %H:%M")
        # api-tennis.com docs indicate Europe/Berlin as default timezone when
        # timezone is not explicitly requested.
        berlin = ZoneInfo("Europe/Berlin")
        return naive_local.replace(tzinfo=berlin).astimezone(timezone.utc)
    except Exception:
        return None


def _normalize_status(event_status: str | None, event_live: str | None) -> str | None:
    status = (event_status or "").strip().lower()
    live = (event_live or "").strip()

    if status == "finished":
        return "finished"
    if live == "1":
        return "live"
    if status in {"", "not started", "scheduled"}:
        return "scheduled"
    return status or None


def _extract_surface(raw_payload: dict | None) -> str | None:
    if not raw_payload:
        return None

    # TODO: provider docs for get_fixtures do not expose a dedicated surface field.
    # Keep surface nullable until there is an explicit source field.
    return None
