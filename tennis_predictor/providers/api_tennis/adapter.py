from datetime import date

from tennis_predictor.providers.api_tennis.client import ApiTennisClient
from tennis_predictor.providers.api_tennis.schemas import ApiTennisMatchSchema
from tennis_predictor.providers.interfaces import TennisSourceAdapter
from tennis_predictor.providers.types import ProviderMatch, ProviderMatchDetails


class ApiTennisAdapter(TennisSourceAdapter):
    """Concrete adapter for api-tennis.com.

    Provider docs reference:
    - `get_fixtures`
    - `get_livescore`

    The adapter is fail-closed and returns empty results on provider errors.
    """

    def __init__(self) -> None:
        self._client = ApiTennisClient()

    def close(self) -> None:
        self._client.close()

    def fetch_active_matches(self) -> list[ProviderMatch]:
        today = date.today().isoformat()
        fixtures = self._client.get_fixtures(date_start=today, date_stop=today)
        live = self._client.get_livescore()

        by_id: dict[str, ProviderMatch] = {}

        for row in fixtures:
            model = self._to_provider_match(row)
            # Active interpreted as non-finished same-day fixtures.
            # TODO: confirm provider-specific definition of "active" if
            # broader windowing is required.
            if (model.event_status or "").lower() != "finished":
                by_id[model.source_event_id] = model

        for row in live:
            model = self._to_provider_match(row)
            by_id[model.source_event_id] = model

        return list(by_id.values())

    def fetch_live_matches(self) -> list[ProviderMatch]:
        rows = self._client.get_livescore()
        return [self._to_provider_match(row) for row in rows]

    def fetch_match_details(self, source_event_id: str) -> ProviderMatchDetails | None:
        rows = self._client.get_fixtures(match_key=source_event_id)
        if not rows:
            return None

        row = rows[0]
        return ProviderMatchDetails(
            match=self._to_provider_match(row),
            scores=row.scores,
            pointbypoint=row.pointbypoint,
            raw=row.model_dump(mode="python"),
        )

    def fetch_finished_matches(self, since: date) -> list[ProviderMatch]:
        today = date.today().isoformat()
        rows = self._client.get_fixtures(date_start=since.isoformat(), date_stop=today)

        # Provider docs do not describe server-side filters for finished status
        # on fixtures beyond date range; filter client-side.
        return [
            self._to_provider_match(row)
            for row in rows
            if (row.event_status or "").lower() == "finished"
        ]

    @staticmethod
    def _to_provider_match(row: ApiTennisMatchSchema) -> ProviderMatch:
        return ProviderMatch(
            source_event_id=row.event_key,
            event_date=row.event_date,
            event_time=row.event_time,
            tournament_name=row.tournament_name,
            tournament_key=row.tournament_key,
            event_type_type=row.event_type_type,
            first_player=row.event_first_player,
            first_player_key=row.first_player_key,
            second_player=row.event_second_player,
            second_player_key=row.second_player_key,
            event_status=row.event_status,
            event_live=row.event_live,
            event_winner=row.event_winner,
            event_final_result=row.event_final_result,
        )
