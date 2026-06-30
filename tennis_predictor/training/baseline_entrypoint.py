from tennis_predictor.training.baseline_training import run_baseline_training


def run_baseline_training_job(limit: int = 50000) -> dict:
    return run_baseline_training(limit=limit)
