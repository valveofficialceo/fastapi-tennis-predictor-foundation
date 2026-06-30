import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from tennis_predictor.inference.repository import InferenceRepository
from tennis_predictor.inference.schemas import InferenceResult
from tennis_predictor.matches.service import MatchReadService
from tennis_predictor.training.catboost_predictor import CatBoostMatchWinnerPredictor
from tennis_predictor.training.feature_builder import FeatureBuilder
from tennis_predictor.training.model_registry import ModelRegistryService


class PreMatchInferenceService:
    ELIGIBLE_STATUSES = {"scheduled"}

    def __init__(self) -> None:
        self._registry = ModelRegistryService()
        self._repo = InferenceRepository()
        self._match_read = MatchReadService()

    def predict_for_match(self, match_id: int) -> InferenceResult:
        meta = self._repo.get_match_meta(match_id)
        if meta is None:
            return self._reject(match_id, "match_not_found")

        validated = self._match_read.get_match_by_id(match_id)
        if validated is None:
            return self._reject(match_id, "match_not_validated")

        if not meta.get("source_event_id"):
            return self._reject(match_id, "missing_source_event_id")

        status = (meta.get("status") or "").lower().strip()
        if status not in self.ELIGIBLE_STATUSES:
            return self._reject(match_id, "status_not_eligible_for_prematch")

        active = self._registry.resolve_active_model(model_name="catboost_baseline")
        if active is None:
            return self._reject(match_id, "no_active_model")

        feature_builder = FeatureBuilder(feature_version=active.feature_version or "v1.0.0")
        try:
            feature_row = feature_builder.build_features_for_match(match_id, persist_snapshot=True)
        except ValueError as exc:
            return self._reject(match_id, f"feature_unavailable:{exc}")

        feature_columns_path = Path(active.artifact_path) / "feature_columns.json"
        if not feature_columns_path.exists():
            return self._reject(match_id, "missing_feature_columns_artifact")

        feature_columns = json.loads(feature_columns_path.read_text(encoding="utf-8"))
        missing = [col for col in feature_columns if col not in feature_row]
        if missing:
            return self._reject(match_id, f"feature_columns_missing:{','.join(missing)}")

        features_df = pd.DataFrame([{col: feature_row[col] for col in feature_columns}])

        predictor = CatBoostMatchWinnerPredictor(model_path=f"{active.artifact_path}/model.cbm")
        probs = predictor.predict_player1_win_proba(features_df)
        if not probs:
            return self._reject(match_id, "prediction_empty")

        p_player1 = float(probs[0])
        if p_player1 < 0.0 or p_player1 > 1.0:
            return self._reject(match_id, "prediction_out_of_bounds")

        p_player2 = 1.0 - p_player1
        predicted_at = datetime.now(timezone.utc)

        player1_id = meta.get("player1_id")
        player2_id = meta.get("player2_id")
        predicted_winner_id = None
        if player1_id is not None and player2_id is not None:
            predicted_winner_id = player1_id if p_player1 >= 0.5 else player2_id

        self._repo.insert_model_prediction(
            match_id=match_id,
            model_name=active.model_name,
            model_version=active.model_version,
            feature_version=active.feature_version,
            predicted_winner_player_id=predicted_winner_id,
            p_player1=p_player1,
            p_player2=p_player2,
            predicted_at=predicted_at,
        )

        return InferenceResult(
            match_id=match_id,
            eligibility=True,
            eligibility_reason=None,
            p_player1=p_player1,
            p_player2=p_player2,
            model_version=active.model_version,
            feature_version=active.feature_version,
            predicted_at=predicted_at,
        )

    @staticmethod
    def _reject(match_id: int, reason: str) -> InferenceResult:
        return InferenceResult(
            match_id=match_id,
            eligibility=False,
            eligibility_reason=reason,
            p_player1=None,
            p_player2=None,
            model_version=None,
            feature_version=None,
            predicted_at=None,
        )
