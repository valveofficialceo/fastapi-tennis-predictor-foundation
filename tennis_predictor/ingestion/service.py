"""One-shot ingestion cycle service for api-tennis.com."""

import logging
from datetime import date, datetime, timezone

from tennis_predictor.ingestion.normalization import normalize_provider_match
from tennis_predictor.ingestion.repository import IngestionRepository
from tennis_predictor.providers.api_tennis import ApiTennisAdapter

logger = logging.getLogger(__name__)


class IngestionService:
    SOURCE_NAME = "api-tennis.com"

    def __init__(self) -> None:
        self._adapter = ApiTennisAdapter()
        self._repo = IngestionRepository()

    def close(self) -> None:
        self._adapter.close()

    def run_single_cycle(self) -> dict[str, object]:
        """Run one ingestion cycle.

        Sequence per event:
        1. fetch current active matches
        2. fetch raw event details
        3. persist raw payload into raw_ingestion_log
        4. normalize
        5. persist canonical rows (players, aliases, tournaments, matches)

        The cycle is fail-closed and idempotent where possible.
        """

        today = date.today()
        active_matches = self._adapter.fetch_active_matches()
        finished_matches = self._adapter.fetch_finished_matches(since=today)

        by_id = {item.source_event_id: item for item in active_matches}
        for item in finished_matches:
            by_id[item.source_event_id] = item

        cycle_matches = list(by_id.values())
        if not cycle_matches:
            logger.info("ingestion_cycle_empty", extra={"provider": self.SOURCE_NAME})
            return {"fetched": 0, "persisted": 0, "failed": 0, "source_to_match_id": {}}

        persisted = 0
        failed = 0
        source_to_match_id: dict[str, int] = {}

        for provider_match in cycle_matches:
            source_event_id = provider_match.source_event_id

            details = self._adapter.fetch_match_details(source_event_id)
            raw_payload = details.raw if details is not None else provider_match.model_dump(mode="python")

            # Raw payload must be stored before normalization/persistence.
            self._repo.log_raw_payload(
                source_name=self.SOURCE_NAME,
                record_type="match",
                source_event_id=source_event_id,
                payload=raw_payload,
                status="received",
            )

            try:
                normalized = normalize_provider_match(
                    source_name=self.SOURCE_NAME,
                    match=provider_match,
                    raw_payload=raw_payload,
                )

                first_player_id = None
                second_player_id = None
                tournament_id = None

                if normalized.first_player_name:
                    first_player_id = self._repo.get_or_create_player(full_name=normalized.first_player_name)
                    self._repo.ensure_player_alias(
                        player_id=first_player_id,
                        alias=normalized.first_player_name,
                        source_name=self.SOURCE_NAME,
                    )
                    if provider_match.first_player_key:
                        self._repo.ensure_source_player_key_alias(
                            player_id=first_player_id,
                            source_player_key=provider_match.first_player_key,
                            source_name=self.SOURCE_NAME,
                        )

                if normalized.second_player_name:
                    second_player_id = self._repo.get_or_create_player(full_name=normalized.second_player_name)
                    self._repo.ensure_player_alias(
                        player_id=second_player_id,
                        alias=normalized.second_player_name,
                        source_name=self.SOURCE_NAME,
                    )
                    if provider_match.second_player_key:
                        self._repo.ensure_source_player_key_alias(
                            player_id=second_player_id,
                            source_player_key=provider_match.second_player_key,
                            source_name=self.SOURCE_NAME,
                        )

                if normalized.tournament_name:
                    tournament_id = self._repo.get_or_create_tournament(
                        name=normalized.tournament_name,
                        surface=normalized.surface,
                    )
                    if provider_match.tournament_key:
                        self._repo.ensure_source_tournament_alias(
                            tournament_id=tournament_id,
                            source_tournament_key=provider_match.tournament_key,
                            source_name=self.SOURCE_NAME,
                        )

                match_id = self._repo.upsert_source_match(
                    source_name=normalized.source_name,
                    source_event_id=normalized.source_event_id,
                    tournament_id=tournament_id,
                    home_player_id=first_player_id,
                    away_player_id=second_player_id,
                    scheduled_at=normalized.scheduled_at,
                    status=normalized.status,
                )

                if normalized.status == "finished":
                    winner_id = None
                    loser_id = None
                    if (provider_match.event_winner or "") == "First Player":
                        winner_id = first_player_id
                        loser_id = second_player_id
                    elif (provider_match.event_winner or "") == "Second Player":
                        winner_id = second_player_id
                        loser_id = first_player_id

                    completed_at = normalized.scheduled_at or datetime.now(timezone.utc)
                    self._repo.upsert_match_result(
                        match_id=match_id,
                        winner_player_id=winner_id,
                        loser_player_id=loser_id,
                        score_text=provider_match.event_final_result,
                        completed_at=completed_at,
                    )

                self._repo.log_raw_payload(
                    source_name=self.SOURCE_NAME,
                    record_type="match",
                    source_event_id=source_event_id,
                    payload={"match_id": match_id},
                    status="persisted",
                )
                source_to_match_id[source_event_id] = match_id
                persisted += 1

            except Exception as exc:
                failed += 1
                logger.exception("ingestion_cycle_match_failed event=%s", source_event_id)
                self._repo.log_raw_payload(
                    source_name=self.SOURCE_NAME,
                    record_type="match",
                    source_event_id=source_event_id,
                    payload=raw_payload,
                    status="error",
                    message=str(exc),
                )

        return {
            "fetched": len(cycle_matches),
            "persisted": persisted,
            "failed": failed,
            "source_to_match_id": source_to_match_id,
        }
