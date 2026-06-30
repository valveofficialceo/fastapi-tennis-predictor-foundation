# tennis_predictor

Python 3.11 FastAPI backend with PostgreSQL, SQLAlchemy, Alembic, and data ingestion from api-tennis.com.

## Project structure

```text
.
|-- alembic/
|   |-- env.py
|   |-- script.py.mako
|   `-- versions/
|       `-- 0001_initial_schema.py
|-- tennis_predictor/
|   |-- __init__.py
|   |-- main.py
|   |-- core/
|   |   |-- __init__.py
|   |   `-- config.py
|   |-- db/
|   |   |-- __init__.py
|   |   |-- base.py
|   |   `-- session.py
|   |-- ingestion/
|   |   |-- __init__.py
|   |   |-- entrypoint.py
|   |   |-- normalization.py
|   |   |-- repository.py
|   |   |-- routes.py
|   |   `-- service.py
|   |-- matches/
|   |   |-- __init__.py
|   |   |-- repository.py
|   |   |-- routes.py
|   |   |-- schemas.py
|   |   |-- service.py
|   |   `-- validator.py
|   |-- inference/
|   |   |-- __init__.py
|   |   |-- entrypoint.py
|   |   |-- repository.py
|   |   |-- schemas.py
|   |   `-- service.py
|   |-- training/
|   |   |-- __init__.py
|   |   |-- baseline_entrypoint.py
|   |   |-- baseline_training.py
|   |   |-- catboost_predictor.py
|   |   |-- dataset_builder.py
|   |   |-- dataset_repository.py
|   |   |-- entrypoint.py
|   |   |-- feature_builder.py
|   |   |-- feature_definitions.py
|   |   |-- feature_entrypoint.py
|   |   |-- feature_repository.py
|   |   |-- model_registry.py
|   |   |-- predictor_interface.py
|   |   |-- predictor_loader.py
|   |   `-- registry_entrypoint.py
|   `-- models/
|       |-- __init__.py
|       `-- tennis.py
|-- tests/
|   `-- test_health.py
|-- .env.example
|-- alembic.ini
|-- Dockerfile
|-- docker-compose.yml
|-- pytest.ini
|-- README.md
`-- requirements.txt
```

## Prerequisites

- Python 3.11
- Docker & Docker Compose (for containerised run)
- A valid **api-tennis.com** API key

## Local startup

1. Create and activate a virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create environment file and add your api-tennis.com key:

```bash
cp .env.example .env
# edit .env and set TENNIS_API_KEY=your_key_here
```

4. Run migrations:

```bash
alembic upgrade head
```

5. Start the API:

```bash
uvicorn tennis_predictor.main:app --host 0.0.0.0 --port 8000 --reload
```

6. Health checks:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/health/db
```

## Ingestion

Run one ingestion cycle via API:

```bash
curl -X POST "http://localhost:8000/ingest/cycle"
```

Run one ingestion cycle as a callable entrypoint:

```bash
python -c "from tennis_predictor.ingestion.entrypoint import run_ingestion_cycle; print(run_ingestion_cycle())"
```

## Read Endpoints

Validated active matches:

```bash
curl "http://localhost:8000/matches/active"
```

Validated live matches:

```bash
curl "http://localhost:8000/matches/live"
```

Validated match by id:

```bash
curl "http://localhost:8000/matches/1"
```

## Historical Training Dataset

Build a dataframe from completed persisted matches:

```bash
python -c "from tennis_predictor.training.entrypoint import build_training_dataframe; df = build_training_dataframe(); print(df.shape); print(df.head(5).to_dict(orient='records'))"
```

## Feature Builder

Build features for one match id:

```bash
python -c "from tennis_predictor.training.feature_entrypoint import build_features_for_match; print(build_features_for_match(1, persist_snapshot=True))"
```

Build training feature dataframe:

```bash
python -c "from tennis_predictor.training.feature_entrypoint import build_training_features_dataframe; df = build_training_features_dataframe(limit=50000, persist_snapshots=False); print(df.shape); print(df.head(5).to_dict(orient='records'))"
```

## Baseline ML Training

Run baseline CatBoost training with time-based split:

```bash
python -c "from tennis_predictor.training.baseline_entrypoint import run_baseline_training_job; print(run_baseline_training_job(limit=50000))"
```

Artifacts are stored under:

```text
${ML_ARTIFACTS_PATH}/catboost_baseline/run_<training_run_id>_<model_version>/
```

Metrics are persisted in two places:

```text
1) training_runs.metrics_json
2) artifacts ... /metrics.json
```

## Model Registry

Activate a completed training run:

```bash
python -c "from tennis_predictor.training.registry_entrypoint import activate_model; print(activate_model(training_run_id=1))"
```

Resolve active model:

```bash
python -c "from tennis_predictor.training.registry_entrypoint import get_active_model; print(get_active_model('catboost_baseline'))"
```

Active model selection rules:

```text
1) lifecycle_status == active
2) status == completed
3) artifact_path is not null
4) artifact_path/model.cbm exists on disk
5) latest finished_at wins when multiple active rows exist
```

## Pre-Match Inference

Run pre-match inference for one internal match id:

```bash
python -c "from tennis_predictor.inference.entrypoint import run_prematch_inference; print(run_prematch_inference(match_id=1).model_dump())"
```

Endpoint wiring plan:

```text
POST /inference/prematch/{match_id}
-> calls PreMatchInferenceService.predict_for_match(match_id)
-> returns InferenceResult
```

## Provider Adapter Layer

Provider interface and api-tennis.com adapter live under:

```text
tennis_predictor/providers/interfaces.py
tennis_predictor/providers/types.py
tennis_predictor/providers/api_tennis/
```

Environment variables used by the provider adapter:

```bash
TENNIS_API_KEY
TENNIS_API_BASE_URL
TENNIS_API_TIMEOUT_SECONDS
TENNIS_API_MAX_RETRIES
TENNIS_API_BACKOFF_SECONDS
```

## Alembic commands

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
alembic downgrade -1
```

## Run tests

```bash
pytest
```

## Docker startup

1. Set your API key in ``.env``:

```bash
cp .env.example .env
# edit .env and set TENNIS_API_KEY=your_key_here
```

2. Build and start PostgreSQL and API:

```bash
docker compose up --build
```

3. Run migrations:

```bash
docker compose exec api alembic upgrade head
```

4. Health checks:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/health/db
```
