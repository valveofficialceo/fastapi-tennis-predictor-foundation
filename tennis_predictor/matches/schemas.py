from datetime import datetime

from pydantic import BaseModel


class MatchRead(BaseModel):
    match_id: int
    source_name: str
    source_event_id: str
    status: str
    scheduled_at: datetime | None
    tournament_name: str | None
    first_player_name: str | None
    second_player_name: str | None
