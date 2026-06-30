from pydantic import BaseModel, Field


class ProviderMatch(BaseModel):
    source_event_id: str
    event_date: str
    event_time: str
    tournament_name: str | None = None
    tournament_key: str | None = None
    event_type_type: str | None = None
    first_player: str | None = None
    first_player_key: str | None = None
    second_player: str | None = None
    second_player_key: str | None = None
    event_status: str | None = None
    event_live: str | None = None
    event_winner: str | None = None
    event_final_result: str | None = None


class ProviderMatchDetails(BaseModel):
    match: ProviderMatch
    scores: list[dict] = Field(default_factory=list)
    pointbypoint: list[dict] = Field(default_factory=list)
    raw: dict
