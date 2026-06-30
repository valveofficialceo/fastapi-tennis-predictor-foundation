from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from tennis_predictor.db.session import engine
from tennis_predictor.models.tennis import TrainingRun


@dataclass
class RegisteredModel:
    training_run_id: int
    model_name: str
    model_version: str
    feature_version: str | None
    artifact_path: str
    metrics: dict | None


class ModelRegistryService:
    """Model registry backed by training_runs.

    Active selection is strict:
    - lifecycle_status must be 'active'
    - status must be 'completed'
    - artifact_path must exist on disk
    """

    def activate_model(self, training_run_id: int) -> bool:
        with Session(engine) as session:
            run = session.scalar(select(TrainingRun).where(TrainingRun.id == training_run_id).limit(1))
            if run is None:
                return False
            if run.status != "completed":
                return False
            if not run.artifact_path:
                return False
            model_file = Path(run.artifact_path) / "model.cbm"
            if not model_file.exists():
                return False

            # Archive previous active versions for same model_name.
            active_runs = session.scalars(
                select(TrainingRun)
                .where(TrainingRun.model_name == run.model_name)
                .where(TrainingRun.lifecycle_status == "active")
            ).all()
            for item in active_runs:
                item.lifecycle_status = "archived"

            run.lifecycle_status = "active"
            session.commit()
            return True

    def resolve_active_model(self, model_name: str) -> RegisteredModel | None:
        with Session(engine) as session:
            run = session.scalar(
                select(TrainingRun)
                .where(TrainingRun.model_name == model_name)
                .where(TrainingRun.lifecycle_status == "active")
                .where(TrainingRun.status == "completed")
                .order_by(desc(TrainingRun.finished_at))
                .limit(1)
            )

        if run is None:
            return None
        if not run.artifact_path:
            return None
        model_file = Path(run.artifact_path) / "model.cbm"
        if not model_file.exists():
            return None

        return RegisteredModel(
            training_run_id=run.id,
            model_name=run.model_name,
            model_version=run.model_version,
            feature_version=run.feature_version,
            artifact_path=run.artifact_path,
            metrics=run.metrics_json,
        )
