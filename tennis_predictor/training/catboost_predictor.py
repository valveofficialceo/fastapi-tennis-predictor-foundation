from pathlib import Path

import pandas as pd
from catboost import CatBoostClassifier

from tennis_predictor.training.predictor_interface import MatchWinnerPredictor


class CatBoostMatchWinnerPredictor(MatchWinnerPredictor):
    def __init__(self, model_path: str) -> None:
        path = Path(model_path)
        if not path.exists():
            raise FileNotFoundError(f"model artifact not found: {model_path}")
        self._model = CatBoostClassifier()
        self._model.load_model(str(path))

    def predict_player1_win_proba(self, features: pd.DataFrame) -> list[float]:
        if features.empty:
            return []
        proba = self._model.predict_proba(features)[:, 1]
        return [float(x) for x in proba]
