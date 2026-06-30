from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, desc, or_, select
from sqlalchemy.orm import Session

from tennis_predictor.db.session import engine
from tennis_predictor.models.tennis import FeatureSnapshot, Match, MatchResult, OddsSnapshot, Tournament


@dataclass
class MatchContext:
    match_id: int
    player1_id: int | None
    player2_id: int | None
    scheduled_at: datetime | None
    tournament_level: str | None
    surface: str | None


@dataclass
class PastResult:
    completed_at: datetime
    winner_player_id: int
    loser_player_id: int
    surface: str | None


class FeatureRepository:
    def get_match_context(self, match_id: int) -> MatchContext | None:
        stmt = (
            select(
                Match.id,
                Match.home_player_id,
                Match.away_player_id,
                Match.scheduled_at,
                Tournament.level,
                Tournament.surface,
            )
            .outerjoin(Tournament, Tournament.id == Match.tournament_id)
            .where(Match.id == match_id)
            .limit(1)
        )
        with Session(engine) as session:
            row = session.execute(stmt).first()
        if not row:
            return None
        return MatchContext(
            match_id=row[0],
            player1_id=row[1],
            player2_id=row[2],
            scheduled_at=_ensure_utc(row[3]),
            tournament_level=row[4],
            surface=row[5],
        )

    def list_player_past_results(
        self,
        *,
        player_id: int,
        as_of: datetime,
        limit: int | None = None,
        days: int | None = None,
        surface: str | None = None,
    ) -> list[PastResult]:
        stmt = (
            select(
                MatchResult.completed_at,
                MatchResult.winner_player_id,
                MatchResult.loser_player_id,
                Tournament.surface,
            )
            .join(Match, Match.id == MatchResult.match_id)
            .outerjoin(Tournament, Tournament.id == Match.tournament_id)
            .where(MatchResult.completed_at.is_not(None))
            .where(MatchResult.completed_at < as_of)
            .where(or_(MatchResult.winner_player_id == player_id, MatchResult.loser_player_id == player_id))
            .order_by(desc(MatchResult.completed_at))
        )

        if days is not None:
            stmt = stmt.where(MatchResult.completed_at >= as_of - timedelta(days=days))
        if surface is not None:
            stmt = stmt.where(Tournament.surface == surface)
        if limit is not None:
            stmt = stmt.limit(limit)

        with Session(engine) as session:
            rows = session.execute(stmt).all()

        out: list[PastResult] = []
        for row in rows:
            completed = _ensure_utc(row[0])
            if completed is None:
                continue
            out.append(
                PastResult(
                    completed_at=completed,
                    winner_player_id=row[1],
                    loser_player_id=row[2],
                    surface=row[3],
                )
            )
        return out

    def list_h2h_results(self, *, player1_id: int, player2_id: int, as_of: datetime) -> list[PastResult]:
        stmt = (
            select(
                MatchResult.completed_at,
                MatchResult.winner_player_id,
                MatchResult.loser_player_id,
                Tournament.surface,
            )
            .join(Match, Match.id == MatchResult.match_id)
            .outerjoin(Tournament, Tournament.id == Match.tournament_id)
            .where(MatchResult.completed_at.is_not(None))
            .where(MatchResult.completed_at < as_of)
            .where(
                or_(
                    and_(
                        MatchResult.winner_player_id == player1_id,
                        MatchResult.loser_player_id == player2_id,
                    ),
                    and_(
                        MatchResult.winner_player_id == player2_id,
                        MatchResult.loser_player_id == player1_id,
                    ),
                )
            )
            .order_by(desc(MatchResult.completed_at))
        )
        with Session(engine) as session:
            rows = session.execute(stmt).all()

        result: list[PastResult] = []
        for row in rows:
            completed = _ensure_utc(row[0])
            if completed is None:
                continue
            result.append(
                PastResult(
                    completed_at=completed,
                    winner_player_id=row[1],
                    loser_player_id=row[2],
                    surface=row[3],
                )
            )
        return result

    def get_latest_odds_before(self, *, match_id: int, as_of: datetime) -> tuple[float | None, float | None]:
        stmt = (
            select(OddsSnapshot.home_odds, OddsSnapshot.away_odds)
            .where(OddsSnapshot.match_id == match_id)
            .where(OddsSnapshot.captured_at <= as_of)
            .order_by(desc(OddsSnapshot.captured_at), desc(OddsSnapshot.id))
            .limit(1)
        )
        with Session(engine) as session:
            row = session.execute(stmt).first()

        if not row:
            return (None, None)
        return (float(row[0]) if row[0] is not None else None, float(row[1]) if row[1] is not None else None)

    def upsert_feature_snapshot(self, *, match_id: int, feature_version: str, features_json: dict) -> None:
        with Session(engine) as session:
            existing = session.scalar(
                select(FeatureSnapshot)
                .where(FeatureSnapshot.match_id == match_id)
                .where(FeatureSnapshot.feature_set_version == feature_version)
                .limit(1)
            )
            if existing is None:
                session.add(
                    FeatureSnapshot(
                        match_id=match_id,
                        feature_set_version=feature_version,
                        features_json=features_json,
                    )
                )
                session.commit()
                return

            existing.features_json = features_json
            session.commit()


def _ensure_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
