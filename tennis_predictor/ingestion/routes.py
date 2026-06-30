"""FastAPI route for one ingestion cycle."""

from fastapi import APIRouter

from tennis_predictor.ingestion.entrypoint import run_ingestion_cycle

router = APIRouter(prefix="/ingest", tags=["ingestion"])


@router.post("/cycle")
def ingest_cycle() -> dict[str, object]:
    return run_ingestion_cycle()
