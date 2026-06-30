"""Callable entrypoint for one ingestion cycle."""

from tennis_predictor.ingestion.service import IngestionService


def run_ingestion_cycle() -> dict[str, object]:
    service = IngestionService()
    try:
        return service.run_single_cycle()
    finally:
        service.close()
