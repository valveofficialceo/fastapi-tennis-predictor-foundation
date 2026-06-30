from datetime import datetime

import pandas as pd

from tennis_predictor.training.dataset_builder import build_historical_training_dataframe
from tennis_predictor.training.feature_definitions import (
    FEATURE_VERSION,
    LAST_N_DAYS,
    LAST_N_MATCHES,
    RECENT_FORM_MATCHES,
    MatchFeatureSet,
)
from tennis_predictor.training.feature_repository import FeatureRepository


class FeatureBuilder:
    def __init__(self, feature_version: str = FEATURE_VERSION) -> None:
        self._repo = FeatureRepository()
        self.feature_version = feature_version

    def build_features_for_match(self, match_id: int, *, persist_snapshot: bool = False) -> dict:
        context = self._repo.get_match_context(match_id)
        if context is None:
            raise ValueError(f"match_id {match_id} not found")
        if context.scheduled_at is None:
            raise ValueError(f"match_id {match_id} missing scheduled_at")
        if context.player1_id is None or context.player2_id is None:
            raise ValueError(f"match_id {match_id} missing player mapping")

        as_of = context.scheduled_at

        p1_last_n = self._repo.list_player_past_results(
            player_id=context.player1_id,
            as_of=as_of,
            limit=LAST_N_MATCHES,
        )
        p2_last_n = self._repo.list_player_past_results(
            player_id=context.player2_id,
            as_of=as_of,
            limit=LAST_N_MATCHES,
        )

        p1_last_days = self._repo.list_player_past_results(
            player_id=context.player1_id,
            as_of=as_of,
            days=LAST_N_DAYS,
        )
        p2_last_days = self._repo.list_player_past_results(
            player_id=context.player2_id,
            as_of=as_of,
            days=LAST_N_DAYS,
        )

        p1_surface = self._repo.list_player_past_results(
            player_id=context.player1_id,
            as_of=as_of,
            surface=context.surface,
        ) if context.surface else []
        p2_surface = self._repo.list_player_past_results(
            player_id=context.player2_id,
            as_of=as_of,
            surface=context.surface,
        ) if context.surface else []

        h2h = self._repo.list_h2h_results(
            player1_id=context.player1_id,
            player2_id=context.player2_id,
            as_of=as_of,
        )

        odds_home, odds_away = self._repo.get_latest_odds_before(match_id=match_id, as_of=as_of)

        feature_obj = MatchFeatureSet(
            feature_version=self.feature_version,
            match_id=match_id,
            player1_hist_match_count=_safe_count(p1_last_days),
            player2_hist_match_count=_safe_count(p2_last_days),
            player1_win_rate_last_n_matches=_win_rate(p1_last_n, context.player1_id),
            player2_win_rate_last_n_matches=_win_rate(p2_last_n, context.player2_id),
            player1_win_rate_last_n_days=_win_rate(p1_last_days, context.player1_id),
            player2_win_rate_last_n_days=_win_rate(p2_last_days, context.player2_id),
            player1_surface_win_rate=_win_rate(p1_surface, context.player1_id),
            player2_surface_win_rate=_win_rate(p2_surface, context.player2_id),
            h2h_match_count=_safe_count(h2h),
            h2h_player1_win_rate=_win_rate(h2h, context.player1_id),
            player1_days_since_last_match=_days_since_last(p1_last_n, as_of),
            player2_days_since_last_match=_days_since_last(p2_last_n, as_of),
            player1_recent_form_win_rate=_win_rate(p1_last_n[:RECENT_FORM_MATCHES], context.player1_id),
            player2_recent_form_win_rate=_win_rate(p2_last_n[:RECENT_FORM_MATCHES], context.player2_id),
            tournament_level=context.tournament_level,
            surface=context.surface,
            odds_home=odds_home,
            odds_away=odds_away,
            odds_implied_prob_home=_implied_prob(odds_home),
            odds_implied_prob_away=_implied_prob(odds_away),
            odds_implied_prob_diff=_prob_diff(odds_home, odds_away),
        )

        out = feature_obj.model_dump(mode="python")
        if persist_snapshot:
            self._repo.upsert_feature_snapshot(
                match_id=match_id,
                feature_version=self.feature_version,
                features_json=out,
            )
        return out

    def build_training_features_dataframe(self, *, limit: int = 50000, persist_snapshots: bool = False) -> pd.DataFrame:
        base_df = build_historical_training_dataframe(limit=limit)
        if base_df.empty:
            return pd.DataFrame()

        feature_rows: list[dict] = []
        for _, row in base_df.iterrows():
            match_id = int(row["match_id"])
            try:
                feats = self.build_features_for_match(match_id, persist_snapshot=persist_snapshots)
            except ValueError:
                continue

            feature_rows.append(feats)

        if not feature_rows:
            return pd.DataFrame()

        features_df = pd.DataFrame.from_records(feature_rows)
        return base_df.merge(features_df, on="match_id", how="inner")


def _safe_count(items: list) -> int | None:
    return len(items) if items else None


def _win_rate(results: list, player_id: int) -> float | None:
    if not results:
        return None
    wins = sum(1 for item in results if item.winner_player_id == player_id)
    return wins / len(results)


def _days_since_last(results: list, as_of: datetime) -> float | None:
    if not results:
        return None
    last_time = results[0].completed_at
    delta = as_of - last_time
    return delta.total_seconds() / 86400.0


def _implied_prob(odds: float | None) -> float | None:
    if odds is None or odds <= 0:
        return None
    return 1.0 / odds


def _prob_diff(home_odds: float | None, away_odds: float | None) -> float | None:
    home = _implied_prob(home_odds)
    away = _implied_prob(away_odds)
    if home is None or away is None:
        return None
    return home - away
