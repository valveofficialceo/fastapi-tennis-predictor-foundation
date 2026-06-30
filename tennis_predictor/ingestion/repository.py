"""Persistence repository for ingestion and historical-training reads."""

from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tennis_predictor.db.session import engine
from tennis_predictor.models.tennis import Match, MatchResult, Player, PlayerAlias, RawIngestionLog, Tournament


class IngestionRepository:
    def log_raw_payload(
        self,
        *,
        source_name: str,
        record_type: str,
        source_event_id: str | None,
        payload: dict[str, Any],
        status: str,
        message: str | None = None,
    ) -> None:
        with Session(engine) as session:
            session.add(
                RawIngestionLog(
                    source=source_name,
                    record_type=record_type,
                    external_id=source_event_id,
                    payload_json=payload,
                    status=status,
                    message=message,
                )
            )
            session.commit()

    def get_or_create_player(self, *, full_name: str) -> int:
        with Session(engine) as session:
            player = session.scalar(select(Player).where(Player.full_name == full_name).limit(1))
            if player is not None:
                return player.id

            player = Player(full_name=full_name)
            session.add(player)
            session.flush()
            player_id = player.id
            session.commit()
            return player_id

    def ensure_player_alias(self, *, player_id: int, alias: str, source_name: str) -> None:
        with Session(engine) as session:
            existing = session.scalar(
                select(PlayerAlias)
                .where(PlayerAlias.player_id == player_id)
                .where(PlayerAlias.alias == alias)
                .limit(1)
            )
            if existing is None:
                session.add(PlayerAlias(player_id=player_id, alias=alias, source=source_name))
                session.commit()

    def ensure_source_player_key_alias(self, *, player_id: int, source_player_key: str, source_name: str) -> None:
        alias = f"{source_name}:player:{source_player_key}"
        self.ensure_player_alias(player_id=player_id, alias=alias, source=source_name)

    def ensure_source_tournament_alias(self, *, tournament_id: int, source_tournament_key: str, source_name: str) -> None:
        alias = f"{source_name}:tournament:{source_tournament_key}"
        # Reuse player_aliases is not appropriate; keep canonical tournament untouched.
        # TODO: introduce dedicated tournament_aliases table in a later stage.
        # For now this method is a no-op placeholder to keep source key mapping explicit.
        _ = (tournament_id, alias)

    def get_or_create_tournament(self, *, name: str, surface: str | None) -> int:
        with Session(engine) as session:
            stmt = select(Tournament).where(Tournament.name == name)
            if surface is None:
                stmt = stmt.where(Tournament.surface.is_(None))
            else:
                stmt = stmt.where(Tournament.surface == surface)

            tournament = session.scalar(stmt.limit(1))
            if tournament is not None:
                return tournament.id

            tournament = Tournament(name=name, surface=surface)
            session.add(tournament)
            session.flush()
            tournament_id = tournament.id
            session.commit()
            return tournament_id

    def upsert_source_match(
        self,
        *,
        source_name: str,
        source_event_id: str,
        tournament_id: int | None,
        home_player_id: int | None,
        away_player_id: int | None,
        scheduled_at: datetime | None,
        status: str | None,
    ) -> int:
        with Session(engine) as session:
            match = session.scalar(
                select(Match)
                .where(Match.source_name == source_name)
                .where(Match.source_event_id == source_event_id)
                .limit(1)
            )

            if match is None:
                match = Match(
                    source_name=source_name,
                    source_event_id=source_event_id,
                    external_id=source_event_id,
                    tournament_id=tournament_id,
                    home_player_id=home_player_id,
                    away_player_id=away_player_id,
                    scheduled_at=scheduled_at,
                    match_date=scheduled_at.date() if scheduled_at else None,
                    status=status,
                )
                session.add(match)
                session.flush()
                match_id = match.id
                session.commit()
                return match_id

            match.tournament_id = tournament_id
            match.home_player_id = home_player_id
            match.away_player_id = away_player_id
            match.scheduled_at = scheduled_at
            match.match_date = scheduled_at.date() if scheduled_at else None
            match.status = status
            session.flush()
            match_id = match.id
            session.commit()
            return match_id

    def upsert_match_result(
        self,
        *,
        match_id: int,
        winner_player_id: int | None,
        loser_player_id: int | None,
        score_text: str | None,
        completed_at: datetime | None,
    ) -> None:
        with Session(engine) as session:
            result = session.scalar(select(MatchResult).where(MatchResult.match_id == match_id).limit(1))
            if result is None:
                session.add(
                    MatchResult(
                        match_id=match_id,
                        winner_player_id=winner_player_id,
                        loser_player_id=loser_player_id,
                        score_text=score_text,
                        completed_at=completed_at,
                    )
                )
                session.commit()
                return

            result.winner_player_id = winner_player_id
            result.loser_player_id = loser_player_id
            result.score_text = score_text
            result.completed_at = completed_at
            session.commit()

    def list_completed_matches_for_training(self, limit: int = 1000) -> list[dict[str, Any]]:
        with Session(engine) as session:
            stmt = (
                select(Match, MatchResult)
                .join(MatchResult, MatchResult.match_id == Match.id)
                .order_by(MatchResult.completed_at.desc().nullslast())
                .limit(limit)
            )
            rows = session.execute(stmt).all()

        return [
            {
                "match_id": row[0].id,
                "source_name": row[0].source_name,
                "source_event_id": row[0].source_event_id,
                "scheduled_at": row[0].scheduled_at,
                "status": row[0].status,
                "score_text": row[1].score_text,
                "completed_at": row[1].completed_at,
                "winner_player_id": row[1].winner_player_id,
                "loser_player_id": row[1].loser_player_id,
            }
            for row in rows
        ]
