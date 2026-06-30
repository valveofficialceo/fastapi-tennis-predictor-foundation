from abc import ABC, abstractmethod

import pandas as pd


class MatchWinnerPredictor(ABC):
    """Interface for model loading and probability inference."""

    @abstractmethod
    def predict_player1_win_proba(self, features: pd.DataFrame) -> list[float]:
        """Return player1 win probabilities for each row."""
