from dataclasses import dataclass

from tennis_predictor.matches.repository import MatchRecord


@dataclass
class ValidationResult:
    eligible: bool
    reason: str | None = None


class MatchValidator:
    RECOGNIZED_STATUSES = {"scheduled", "live", "finished"}

    def __init__(self, *, source_name: str, latest_event_ids: set[str]) -> None:
        self._source_name = source_name
        self._latest_event_ids = latest_event_ids

    def validate(self, record: MatchRecord) -> ValidationResult:
        if not record.source_name:
            return ValidationResult(False, "missing_source_name")

        if record.source_name != self._source_name:
            return ValidationResult(False, "unsupported_source")

        if not record.source_event_id:
            return ValidationResult(False, "missing_source_event_id")

        if self._is_synthetic_marker(record.source_name, record.source_event_id):
            return ValidationResult(False, "synthetic_marker_detected")

        if record.source_event_id not in self._latest_event_ids:
            return ValidationResult(False, "outside_latest_ingestion_window")

        if not self._is_players_mapped(record):
            return ValidationResult(False, "insufficient_player_mapping")

        if (record.status or "").lower() not in self.RECOGNIZED_STATUSES:
            return ValidationResult(False, "unrecognized_status")

        return ValidationResult(True, None)

    @staticmethod
    def _is_players_mapped(record: MatchRecord) -> bool:
        return bool(record.first_player_name and record.second_player_name)

    @staticmethod
    def _is_synthetic_marker(source_name: str, source_event_id: str) -> bool:
        markers = {"demo", "sample", "synthetic", "mock", "fake", "test"}
        hay = f"{source_name} {source_event_id}".lower()
        return any(marker in hay for marker in markers)
