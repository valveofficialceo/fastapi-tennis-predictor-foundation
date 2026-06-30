from fastapi import APIRouter, HTTPException

from tennis_predictor.matches.schemas import MatchRead
from tennis_predictor.matches.service import MatchReadService

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("/active", response_model=list[MatchRead])
def get_active_matches() -> list[MatchRead]:
    service = MatchReadService()
    return service.get_active_matches()


@router.get("/live", response_model=list[MatchRead])
def get_live_matches() -> list[MatchRead]:
    service = MatchReadService()
    return service.get_live_matches()


@router.get("/{match_id}", response_model=MatchRead)
def get_match_by_id(match_id: int) -> MatchRead:
    service = MatchReadService()
    match_item = service.get_match_by_id(match_id)
    if match_item is None:
        raise HTTPException(status_code=404, detail="match not found")
    return match_item
