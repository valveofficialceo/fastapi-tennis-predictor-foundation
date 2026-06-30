import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from catboost import CatBoostClassifier
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

from tennis_predictor.core.config import get_settings
from tennis_predictor.training.feature_entrypoint import build_training_features_dataframe
from tennis_predictor.training.training_run_repository import TrainingRunRepository


MODEL_NAME = "catboost_baseline"

EXCLUDED_COLUMNS = {
    "match_id",
    "source_name",
    "source_event_id",
    "scheduled_at",
    "completed_at",
    "status",
    "winner_player_id",
    "loser_player_id",
    "score_text",
    "player1_win",
    "feature_version",
}


def run_baseline_training(limit: int = 50000) -> dict:
    settings = get_settings()
    repo = TrainingRunRepository()

    model_version = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id = repo.start_run(model_name=MODEL_NAME, model_version=model_version)

    try:
        df = build_training_features_dataframe(limit=limit, persist_snapshots=False)
        if df.empty or len(df) < 60:
            notes = "insufficient_data"
            metrics = {"row_count": int(len(df))}
            repo.finish_run(
                run_id=run_id,
                status="skipped",
                metrics=metrics,
                notes=notes,
                lifecycle_status="archived",
            )
            return {"status": "skipped", "run_id": run_id, "metrics": metrics, "notes": notes}

        df = df.sort_values("completed_at", ascending=True).reset_index(drop=True)

        train_df, val_df, test_df = _time_split(df)
        if min(len(train_df), len(val_df), len(test_df)) < 20:
            notes = "insufficient_split_size"
            metrics = {
                "row_count": int(len(df)),
                "train_rows": int(len(train_df)),
                "val_rows": int(len(val_df)),
                "test_rows": int(len(test_df)),
            }
            repo.finish_run(
                run_id=run_id,
                status="skipped",
                metrics=metrics,
                notes=notes,
                lifecycle_status="archived",
            )
            return {"status": "skipped", "run_id": run_id, "metrics": metrics, "notes": notes}

        feature_cols = [col for col in df.columns if col not in EXCLUDED_COLUMNS]
        if not feature_cols:
            raise ValueError("no feature columns available")

        cat_cols = [
            col
            for col in feature_cols
            if str(df[col].dtype) in {"object", "string", "category"}
        ]

        X_train = train_df[feature_cols]
        y_train = train_df["player1_win"].astype(int)
        X_val = val_df[feature_cols]
        y_val = val_df["player1_win"].astype(int)
        X_test = test_df[feature_cols]
        y_test = test_df["player1_win"].astype(int)

        model = CatBoostClassifier(
            loss_function="Logloss",
            eval_metric="AUC",
            iterations=600,
            learning_rate=0.05,
            depth=6,
            random_seed=42,
            verbose=False,
            allow_writing_files=False,
        )

        model.fit(
            X_train,
            y_train,
            cat_features=cat_cols,
            eval_set=(X_val, y_val),
            use_best_model=True,
        )

        proba_test = model.predict_proba(X_test)[:, 1]

        metrics = {
            "row_count": int(len(df)),
            "train_rows": int(len(train_df)),
            "val_rows": int(len(val_df)),
            "test_rows": int(len(test_df)),
            "log_loss": float(log_loss(y_test, proba_test)),
            "brier_score": float(brier_score_loss(y_test, proba_test)),
            "roc_auc": float(roc_auc_score(y_test, proba_test)),
            "calibration": _calibration_summary(y_test.to_numpy(), proba_test),
            "feature_version": str(df["feature_version"].iloc[0]) if "feature_version" in df.columns else None,
        }

        train_window_start = train_df["completed_at"].min()
        train_window_end = train_df["completed_at"].max()
        val_window_start = val_df["completed_at"].min()
        val_window_end = val_df["completed_at"].max()

        artifact_dir = _artifact_dir(settings.ml_artifacts_path, MODEL_NAME, model_version, run_id)
        artifact_dir.mkdir(parents=True, exist_ok=True)

        model_path = artifact_dir / "model.cbm"
        metrics_path = artifact_dir / "metrics.json"
        features_path = artifact_dir / "feature_columns.json"

        model.save_model(str(model_path))
        metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        features_path.write_text(json.dumps(feature_cols, indent=2), encoding="utf-8")

        repo.finish_run(
            run_id=run_id,
            status="completed",
            metrics={**metrics, "artifact_dir": str(artifact_dir)},
            notes=None,
            feature_version=metrics.get("feature_version"),
            train_window_start=train_window_start,
            train_window_end=train_window_end,
            validation_window_start=val_window_start,
            validation_window_end=val_window_end,
            artifact_path=str(artifact_dir),
            lifecycle_status="staging",
        )

        return {
            "status": "completed",
            "run_id": run_id,
            "artifact_dir": str(artifact_dir),
            "metrics": metrics,
        }

    except Exception as exc:
        repo.finish_run(
            run_id=run_id,
            status="failed",
            metrics=None,
            notes=str(exc),
            lifecycle_status="archived",
        )
        raise


def _time_split(df):
    n = len(df)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)
    return df.iloc[:train_end], df.iloc[train_end:val_end], df.iloc[val_end:]


def _artifact_dir(base_path: str, model_name: str, model_version: str, run_id: int) -> Path:
    return Path(base_path) / model_name / f"run_{run_id}_{model_version}"


def _calibration_summary(y_true: np.ndarray, y_prob: np.ndarray) -> dict:
    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=10, strategy="quantile")
    # expected calibration error (ECE)
    # computed over bins returned by calibration_curve approximation.
    if len(prob_true) == 0:
        return {"ece": None, "bins": []}

    ece = float(np.mean(np.abs(prob_true - prob_pred)))
    bins = [
        {"prob_true": float(t), "prob_pred": float(p)}
        for t, p in zip(prob_true, prob_pred)
    ]
    return {"ece": ece, "bins": bins}
