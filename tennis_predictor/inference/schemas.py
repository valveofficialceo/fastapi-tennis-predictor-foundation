from datetime import datetime

from pydantic import BaseModel


class InferenceResult(BaseModel):
    match_id: int
    eligibility: bool
    eligibility_reason: str | None
    p_player1: float | None
    p_player2: float | None
    model_version: str | None
    feature_version: str | None
    predicted_at: datetime | None
