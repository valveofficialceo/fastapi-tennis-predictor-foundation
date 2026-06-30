from tennis_predictor.training.dataset_builder import build_historical_training_dataframe


def build_training_dataframe(limit: int = 50000):
    return build_historical_training_dataframe(limit=limit)
