from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from tennis_predictor.db.session import engine
from tennis_predictor.models.tennis import Match, MatchResult, Tournament


@dataclass
class TrainingMatchRow:
    match_id: int
    source_name: str
    source_event_id: str
    scheduled_at: datetime | None
    completed_at: datetime | None
    status: str
    tournament_id: int | None
    tournament_name: str | None
    player1_id: int
    player2_id: int
    winner_player_id: int
    loser_player_id: int
    score_text: str | None


class TrainingDatasetRepository:
    """Read-only repository for historical completed matches."""

    INVALID_STATUSES = {
        "cancelled",
        "canceled",
        "suspended",
        "abandoned",
        "postponed",
        "incomplete",
    }

    def fetch_completed_matches(self, limit: int = 50000) -> list[TrainingMatchRow]:
        stmt = (
            select(
                Match.id,
                Match.source_name,
                Match.source_event_id,
                Match.scheduled_at,
                Match.status,
                Match.tournament_id,
                Tournament.name,
                Match.home_player_id,
                Match.away_player_id,
                MatchResult.winner_player_id,
                MatchResult.loser_player_id,
                MatchResult.score_text,
                MatchResult.completed_at,
            )
            .join(MatchResult, MatchResult.match_id == Match.id)
            .outerjoin(Tournament, Tournament.id == Match.tournament_id)
            .where(Match.source_name.is_not(None))
            .where(Match.source_event_id.is_not(None))
            .where(Match.status.is_not(None))
            .where(Match.status == "finished")
            .where(MatchResult.completed_at.is_not(None))
            .where(Match.home_player_id.is_not(None))
            .where(Match.away_player_id.is_not(None))
            .where(MatchResult.winner_player_id.is_not(None))
            .where(MatchResult.loser_player_id.is_not(None))
            .order_by(MatchResult.completed_at.desc())
            .limit(limit)
        )

        with Session(engine) as session:
            rows = session.execute(stmt).all()

        cleaned: list[TrainingMatchRow] = []
        for row in rows:
            status = (row[4] or "").lower().strip()
            if status in self.INVALID_STATUSES:
                continue

            player1_id = row[7]
            player2_id = row[8]
            winner_id = row[9]
            loser_id = row[10]

            # Keep only internally consistent completed results.
            if winner_id not in {player1_id, player2_id}:
                continue
            if loser_id not in {player1_id, player2_id}:
                continue
            if winner_id == loser_id:
                continue

            cleaned.append(
                TrainingMatchRow(
                    match_id=row[0],
                    source_name=row[1],
                    source_event_id=row[2],
                    scheduled_at=row[3],
                    status=status,
                    tournament_id=row[5],
                    tournament_name=row[6],
                    player1_id=player1_id,
                    player2_id=player2_id,
                    winner_player_id=winner_id,
                    loser_player_id=loser_id,
                    score_text=row[11],
                    completed_at=row[12],
                )
            )

        return cleaned
