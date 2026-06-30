from tennis_predictor.training.catboost_predictor import CatBoostMatchWinnerPredictor
from tennis_predictor.training.model_registry import ModelRegistryService
from tennis_predictor.training.predictor_interface import MatchWinnerPredictor


def load_active_predictor(model_name: str = "catboost_baseline") -> MatchWinnerPredictor | None:
    registry = ModelRegistryService()
    active = registry.resolve_active_model(model_name=model_name)
    if active is None:
        return None
    return CatBoostMatchWinnerPredictor(model_path=f"{active.artifact_path}/model.cbm")
