#!/usr/bin/env python3
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from models.demand import hotel_arrivals, monthly_demand, room_revenue

OUT = ROOT / "outputs"


def values(name: str) -> dict[str, float]:
    frame = pd.read_csv(ROOT / "data" / "assumptions" / f"{name}.csv")
    return dict(zip(frame.iloc[:, 0], pd.to_numeric(frame["value"], errors="coerce")))


def main() -> None:
    dem = values("demand")
    rev = values("tariffs")
    visitors = dem["DEM-001"]
    rooms = dem["DEM-002"]
    occupancy = dem["DEM-003"]
    hotel_guests = hotel_arrivals(rooms, occupancy, dem["DEM-004"], dem["DEM-005"])
    day_guests = visitors - hotel_guests
    if day_guests < 0:
        raise ValueError("Hotel arrivals exceed total unique visitors")
    streams = {
        "hotel": room_revenue(rooms, occupancy, rev["REV-001"]),
        "ski": visitors * dem["DEM-006"] * rev["REV-002"],
        "spa": visitors * dem["DEM-007"] * rev["REV-003"],
        "food": visitors * rev["REV-004"],
        "other": visitors * rev["REV-005"],
        "flagship_events": dem["DEM-008"] * dem["DEM-009"] * rev["REV-006"],
        "regular_events": dem["DEM-010"] * dem["DEM-011"] * rev["REV-007"],
        "sponsorship": rev["REV-008"],
        "venue_rent": rev["REV-009"],
    }
    total = sum(streams.values())
    months = [float(x) for x in dem["DEM-012"].split("|")] if isinstance(dem["DEM-012"], str) else []
    if not months:
        raw = pd.read_csv(ROOT / "data" / "assumptions" / "demand.csv")
        months = [float(x) for x in raw.loc[raw["parameter"] == "seasonality", "value"].iloc[0].split("|")]
    segments = pd.DataFrame({"segment": ["hotel", "day"], "annual_visits": [hotel_guests, day_guests]})
    seasonality = pd.DataFrame({"month": range(1, 13), "share": months})
    capacities = pd.DataFrame({"month": range(1, 13), "max_visits": [dem["DEM-013"]] * 12})
    monthly = monthly_demand(segments, seasonality, capacities)
    OUT.mkdir(exist_ok=True)
    monthly.to_csv(OUT / "demand_monthly.csv", index=False)
    pd.DataFrame({"stream": list(streams), "amount_rub": list(streams.values())}).to_csv(OUT / "revenue_by_stream.csv", index=False)
    result = {
        "annual_unique_visitors": visitors,
        "hotel_arrivals": hotel_guests,
        "day_visitors": day_guests,
        "hotel_share": hotel_guests / visitors,
        "revenue_rub": total,
        "weighted_check_rub": total / visitors,
        "revenue_by_stream": streams,
        "capacity_shortfall_visits": float(monthly["capacity_shortfall"].sum()),
    }
    (OUT / "demand_metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
