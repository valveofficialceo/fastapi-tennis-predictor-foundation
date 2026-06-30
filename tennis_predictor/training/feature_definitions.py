from pydantic import BaseModel


FEATURE_VERSION = "v1.0.0"
LAST_N_MATCHES = 20
LAST_N_DAYS = 90
RECENT_FORM_MATCHES = 5


class MatchFeatureSet(BaseModel):
    feature_version: str
    match_id: int

    player1_hist_match_count: int | None
    player2_hist_match_count: int | None

    player1_win_rate_last_n_matches: float | None
    player2_win_rate_last_n_matches: float | None

    player1_win_rate_last_n_days: float | None
    player2_win_rate_last_n_days: float | None

    player1_surface_win_rate: float | None
    player2_surface_win_rate: float | None

    h2h_match_count: int | None
    h2h_player1_win_rate: float | None

    player1_days_since_last_match: float | None
    player2_days_since_last_match: float | None

    player1_recent_form_win_rate: float | None
    player2_recent_form_win_rate: float | None

    tournament_level: str | None
    surface: str | None

    odds_home: float | None
    odds_away: float | None
    odds_implied_prob_home: float | None
    odds_implied_prob_away: float | None
    odds_implied_prob_diff: float | None
