from __future__ import annotations

import pandas as pd


def debt_schedule(draws: pd.Series, rate: float, grace_periods: int, tenor_periods: int) -> pd.DataFrame:
    if rate < 0:
        raise ValueError("rate must be non-negative")
    if grace_periods < 0 or tenor_periods <= 0 or grace_periods >= tenor_periods:
        raise ValueError("require 0 <= grace_periods < tenor_periods")
    if draws.empty or (draws < 0).any():
        raise ValueError("draws must be non-empty and non-negative")
    principal_due = float(draws.sum()) / (tenor_periods - grace_periods)
    draws = draws.reindex(range(tenor_periods), fill_value=0.0)
    opening = 0.0
    rows = []
    for period, draw in draws.items():
        interest = (opening + 0.5 * float(draw)) * rate
        scheduled = principal_due if period >= grace_periods else 0.0
        principal = min(opening + float(draw), scheduled)
        closing = opening + float(draw) - principal
        rows.append({
            "period": period,
            "opening": opening,
            "draw": float(draw),
            "interest": interest,
            "principal": principal,
            "debt_service": interest + principal,
            "closing": closing,
        })
        opening = closing
    return pd.DataFrame(rows).set_index("period")
