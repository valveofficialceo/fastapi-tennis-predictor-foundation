from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from tennis_predictor.core.config import get_settings
from tennis_predictor.db.session import engine
from tennis_predictor.ingestion.routes import router as ingestion_router
from tennis_predictor.matches.routes import router as matches_router

settings = get_settings()
app = FastAPI(title=settings.app_name)

app.include_router(ingestion_router)
app.include_router(matches_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def health_db() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail=f"database unavailable: {exc}") from exc
    return {"status": "ok"}
