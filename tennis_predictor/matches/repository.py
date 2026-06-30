import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, aliased

from tennis_predictor.db.session import engine
from tennis_predictor.models.tennis import Match, Player, RawIngestionLog, Tournament

logger = logging.getLogger(__name__)


@dataclass
class MatchRecord:
    match_id: int
    source_name: str | None
    source_event_id: str | None
    status: str | None
    scheduled_at: datetime | None
    tournament_name: str | None
    first_player_name: str | None
    second_player_name: str | None


class MatchReadRepository:
    def fetch_matches(self) -> list[MatchRecord]:
        hp = aliased(Player)
        ap = aliased(Player)

        stmt = (
            select(
                Match.id,
                Match.source_name,
                Match.source_event_id,
                Match.status,
                Match.scheduled_at,
                Tournament.name,
                hp.full_name,
                ap.full_name,
            )
            .select_from(Match)
            .outerjoin(Tournament, Match.tournament_id == Tournament.id)
            .outerjoin(hp, Match.home_player_id == hp.id)
            .outerjoin(ap, Match.away_player_id == ap.id)
        )

        try:
            with Session(engine) as session:
                rows = session.execute(stmt).all()
        except SQLAlchemyError:
            logger.error("matches_read_db_error")
            return []

        return [
            MatchRecord(
                match_id=row[0],
                source_name=row[1],
                source_event_id=row[2],
                status=row[3],
                scheduled_at=row[4],
                tournament_name=row[5],
                first_player_name=row[6],
                second_player_name=row[7],
            )
            for row in rows
        ]

    def fetch_match_by_id(self, match_id: int) -> MatchRecord | None:
        all_rows = self.fetch_matches()
        for row in all_rows:
            if row.match_id == match_id:
                return row
        return None

    def latest_ingestion_event_ids(self, source_name: str, window_minutes: int = 30) -> set[str]:
        try:
            with Session(engine) as session:
                max_created = session.scalar(
                    select(func.max(RawIngestionLog.created_at)).where(
                        RawIngestionLog.source == source_name,
                        RawIngestionLog.record_type == "match",
                        RawIngestionLog.status.in_(["received", "persisted"]),
                    )
                )

                if max_created is None:
                    return set()

                if max_created.tzinfo is None:
                    max_created = max_created.replace(tzinfo=timezone.utc)

                cutoff = max_created - timedelta(minutes=window_minutes)

                ids = session.scalars(
                    select(RawIngestionLog.external_id).where(
                        RawIngestionLog.source == source_name,
                        RawIngestionLog.record_type == "match",
                        RawIngestionLog.status.in_(["received", "persisted"]),
                        RawIngestionLog.created_at >= cutoff,
                        RawIngestionLog.external_id.is_not(None),
                    )
                ).all()
        except SQLAlchemyError:
            logger.error("matches_ingestion_window_db_error")
            return set()

        return {item for item in ids if item}
