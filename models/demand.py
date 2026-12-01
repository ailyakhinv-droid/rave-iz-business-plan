from __future__ import annotations

import pandas as pd


def _validate_hotel(rooms: float, occupancy: float, guests_per_room: float, nights: float, days: int) -> None:
    if rooms < 0:
        raise ValueError("rooms must be non-negative")
    if not 0 < occupancy <= 1:
        raise ValueError("occupancy must be in (0, 1]")
    if guests_per_room <= 0:
        raise ValueError("guests_per_room must be positive")
    if nights <= 0:
        raise ValueError("nights must be positive")
    if days <= 0:
        raise ValueError("days must be positive")


def hotel_arrivals(rooms: float, occupancy: float, guests_per_room: float, nights: float, days: int = 365) -> float:
    _validate_hotel(rooms, occupancy, guests_per_room, nights, days)
    return rooms * days * occupancy * guests_per_room / nights


def room_revenue(rooms: float, occupancy: float, adr: float, days: int = 365) -> float:
    if adr < 0:
        raise ValueError("adr must be non-negative")
    _validate_hotel(rooms, occupancy, 1, 1, days)
    return rooms * days * occupancy * adr


def monthly_demand(annual_segments: pd.DataFrame, seasonality: pd.DataFrame, capacities: pd.DataFrame) -> pd.DataFrame:
    if annual_segments.empty or seasonality.empty or capacities.empty:
        raise ValueError("inputs must not be empty")
    if annual_segments["segment"].duplicated().any():
        raise ValueError("segments must be unique")
    if seasonality["month"].duplicated().any() or capacities["month"].duplicated().any():
        raise ValueError("months must be unique")
    if (annual_segments["annual_visits"] < 0).any() or (capacities["max_visits"] < 0).any():
        raise ValueError("visits and capacities must be non-negative")
    if (seasonality["share"] < 0).any():
        raise ValueError("seasonality shares must be non-negative")
    if abs(seasonality["share"].sum() - 1) > 1e-9:
        raise ValueError("seasonality shares must sum to 100%")
    months = seasonality[["month", "share"]].merge(capacities[["month", "max_visits"]], on="month", how="inner")
    if len(months) != len(seasonality):
        raise ValueError("capacity is missing for a seasonality month")
    frame = annual_segments.merge(months, how="cross")
    frame["unconstrained_visits"] = frame["annual_visits"] * frame["share"]
    totals = frame.groupby("month")["unconstrained_visits"].transform("sum")
    factors = (frame["max_visits"] / totals).where(totals > 0, 0).clip(upper=1)
    frame["visits"] = frame["unconstrained_visits"] * factors
    frame["capacity_shortfall"] = frame["unconstrained_visits"] - frame["visits"]
    return frame[["segment", "month", "unconstrained_visits", "visits", "capacity_shortfall"]]
