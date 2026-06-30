from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tennis_predictor.db.session import engine
from tennis_predictor.models.tennis import Match, ModelPrediction


class InferenceRepository:
    def get_match_meta(self, match_id: int) -> dict[str, Any] | None:
        stmt = (
            select(
                Match.id,
                Match.source_name,
                Match.source_event_id,
                Match.status,
                Match.home_player_id,
                Match.away_player_id,
            )
            .where(Match.id == match_id)
            .limit(1)
        )
        with Session(engine) as session:
            row = session.execute(stmt).first()
        if not row:
            return None
        return {
            "match_id": row[0],
            "source_name": row[1],
            "source_event_id": row[2],
            "status": row[3],
            "player1_id": row[4],
            "player2_id": row[5],
        }

    def insert_model_prediction(
        self,
        *,
        match_id: int,
        model_name: str,
        model_version: str,
        feature_version: str | None,
        predicted_winner_player_id: int | None,
        p_player1: float,
        p_player2: float,
        predicted_at: datetime,
    ) -> None:
        with Session(engine) as session:
            session.add(
                ModelPrediction(
                    match_id=match_id,
                    model_name=model_name,
                    model_version=model_version,
                    feature_version=feature_version,
                    predicted_winner_player_id=predicted_winner_player_id,
                    p_player1=Decimal(str(p_player1)),
                    p_player2=Decimal(str(p_player2)),
                    confidence=Decimal(str(p_player1)),
                    generated_at=predicted_at,
                )
            )
            session.commit()
