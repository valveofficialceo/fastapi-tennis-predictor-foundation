from typing import Any

from pydantic import BaseModel, Field


class ApiTennisMatchSchema(BaseModel):
    event_key: str
    event_date: str
    event_time: str
    event_first_player: str | None = None
    first_player_key: str | None = None
    event_second_player: str | None = None
    second_player_key: str | None = None
    event_final_result: str | None = None
    event_game_result: str | None = None
    event_serve: str | None = None
    event_winner: str | None = None
    event_status: str | None = None
    event_type_type: str | None = None
    tournament_name: str | None = None
    tournament_key: str | None = None
    tournament_round: str | None = None
    tournament_season: str | None = None
    event_live: str | None = None
    event_qualification: str | None = None
    event_first_player_logo: str | None = None
    event_second_player_logo: str | None = None
    pointbypoint: list[dict[str, Any]] = Field(default_factory=list)
    scores: list[dict[str, Any]] = Field(default_factory=list)


class ApiTennisEnvelopeSchema(BaseModel):
    success: int
    result: Any = None
    error: str | None = None
