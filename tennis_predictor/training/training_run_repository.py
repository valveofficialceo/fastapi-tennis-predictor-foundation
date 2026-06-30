from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from tennis_predictor.db.session import engine
from tennis_predictor.models.tennis import TrainingRun


class TrainingRunRepository:
    def start_run(self, *, model_name: str, model_version: str) -> int:
        with Session(engine) as session:
            run = TrainingRun(
                model_name=model_name,
                model_version=model_version,
                started_at=datetime.now(timezone.utc),
                status="running",
                lifecycle_status="staging",
            )
            session.add(run)
            session.flush()
            run_id = run.id
            session.commit()
            return run_id

    def finish_run(
        self,
        *,
        run_id: int,
        status: str,
        metrics: dict | None = None,
        notes: str | None = None,
        feature_version: str | None = None,
        train_window_start: datetime | None = None,
        train_window_end: datetime | None = None,
        validation_window_start: datetime | None = None,
        validation_window_end: datetime | None = None,
        artifact_path: str | None = None,
        lifecycle_status: str | None = None,
    ) -> None:
        with Session(engine) as session:
            run = session.scalar(select(TrainingRun).where(TrainingRun.id == run_id).limit(1))
            if run is None:
                return
            run.status = status
            run.finished_at = datetime.now(timezone.utc)
            run.metrics_json = metrics
            run.notes = notes
            run.feature_version = feature_version
            run.train_window_start = train_window_start
            run.train_window_end = train_window_end
            run.validation_window_start = validation_window_start
            run.validation_window_end = validation_window_end
            run.artifact_path = artifact_path
            if lifecycle_status is not None:
                run.lifecycle_status = lifecycle_status
            session.commit()
