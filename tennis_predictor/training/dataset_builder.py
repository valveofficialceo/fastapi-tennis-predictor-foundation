import logging

import pandas as pd

from tennis_predictor.training.dataset_repository import TrainingDatasetRepository

logger = logging.getLogger(__name__)


TRAINING_COLUMNS = [
    "match_id",
    "source_name",
    "source_event_id",
    "scheduled_at",
    "completed_at",
    "status",
    "tournament_id",
    "tournament_name",
    "player1_id",
    "player2_id",
    "winner_player_id",
    "loser_player_id",
    "score_text",
    "player1_win",
]


def build_historical_training_dataframe(limit: int = 50000) -> pd.DataFrame:
    """Build a training dataframe from real completed DB matches only.

    Target definition:
    - player1_win = 1 if player1 (home_player_id) is winner, else 0
    """
    repo = TrainingDatasetRepository()
    rows = repo.fetch_completed_matches(limit=limit)
    if not rows:
        logger.info("training_dataset_empty")
        return pd.DataFrame(columns=TRAINING_COLUMNS)

    records: list[dict] = []
    for item in rows:
        records.append(
            {
                "match_id": item.match_id,
                "source_name": item.source_name,
                "source_event_id": item.source_event_id,
                "scheduled_at": item.scheduled_at,
                "completed_at": item.completed_at,
                "status": item.status,
                "tournament_id": item.tournament_id,
                "tournament_name": item.tournament_name,
                "player1_id": item.player1_id,
                "player2_id": item.player2_id,
                "winner_player_id": item.winner_player_id,
                "loser_player_id": item.loser_player_id,
                "score_text": item.score_text,
                "player1_win": 1 if item.winner_player_id == item.player1_id else 0,
            }
        )

    return pd.DataFrame.from_records(records, columns=TRAINING_COLUMNS)
