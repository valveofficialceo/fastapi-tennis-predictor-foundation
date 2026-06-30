import logging

from tennis_predictor.matches.repository import MatchReadRepository, MatchRecord
from tennis_predictor.matches.schemas import MatchRead
from tennis_predictor.matches.validator import MatchValidator

logger = logging.getLogger(__name__)


class MatchReadService:
    SOURCE_NAME = "api-tennis.com"

    def __init__(self) -> None:
        self._repo = MatchReadRepository()

    def get_active_matches(self) -> list[MatchRead]:
        return [
            item
            for item in self._eligible_matches()
            if item.status in {"scheduled", "live"}
        ]

    def get_live_matches(self) -> list[MatchRead]:
        return [item for item in self._eligible_matches() if item.status == "live"]

    def get_match_by_id(self, match_id: int) -> MatchRead | None:
        latest_ids = self._repo.latest_ingestion_event_ids(self.SOURCE_NAME)
        validator = MatchValidator(source_name=self.SOURCE_NAME, latest_event_ids=latest_ids)
        record = self._repo.fetch_match_by_id(match_id)
        if record is None:
            return None
        result = validator.validate(record)
        if not result.eligible:
            logger.info("match_not_eligible", extra={"match_id": match_id, "reason": result.reason})
            return None
        return self._to_read_model(record)

    def _eligible_matches(self) -> list[MatchRead]:
        latest_ids = self._repo.latest_ingestion_event_ids(self.SOURCE_NAME)
        validator = MatchValidator(source_name=self.SOURCE_NAME, latest_event_ids=latest_ids)

        records = self._repo.fetch_matches()
        eligible: list[MatchRead] = []
        for record in records:
            result = validator.validate(record)
            if not result.eligible:
                continue
            eligible.append(self._to_read_model(record))
        return eligible

    @staticmethod
    def _to_read_model(record: MatchRecord) -> MatchRead:
        return MatchRead(
            match_id=record.match_id,
            source_name=record.source_name or "",
            source_event_id=record.source_event_id or "",
            status=(record.status or "").lower(),
            scheduled_at=record.scheduled_at,
            tournament_name=record.tournament_name,
            first_player_name=record.first_player_name,
            second_player_name=record.second_player_name,
        )
