from tennis_predictor.training.feature_builder import FeatureBuilder


def build_features_for_match(match_id: int, persist_snapshot: bool = True) -> dict:
    builder = FeatureBuilder()
    return builder.build_features_for_match(match_id=match_id, persist_snapshot=persist_snapshot)


def build_training_features_dataframe(limit: int = 50000, persist_snapshots: bool = False):
    builder = FeatureBuilder()
    return builder.build_training_features_dataframe(limit=limit, persist_snapshots=persist_snapshots)
