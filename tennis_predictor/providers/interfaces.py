from abc import ABC, abstractmethod
from datetime import date

from tennis_predictor.providers.types import ProviderMatch, ProviderMatchDetails


class TennisSourceAdapter(ABC):
    """Common interface for tennis event source providers."""

    @abstractmethod
    def fetch_active_matches(self) -> list[ProviderMatch]:
        """Return currently active or upcoming near-term matches."""

    @abstractmethod
    def fetch_live_matches(self) -> list[ProviderMatch]:
        """Return matches currently in progress."""

    @abstractmethod
    def fetch_match_details(self, source_event_id: str) -> ProviderMatchDetails | None:
        """Return detailed information for one source event id."""

    @abstractmethod
    def fetch_finished_matches(self, since: date) -> list[ProviderMatch]:
        """Return finished matches from the provided date onward."""
