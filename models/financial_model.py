from __future__ import annotations

import numpy as np
import numpy_financial as npf
import pandas as pd

from models.debt import debt_schedule


def _payback(flows: pd.Series) -> float:
    nonzero = np.flatnonzero(flows.to_numpy() != 0)
    if not len(nonzero):
        return np.inf
    start = int(nonzero[0])
    cumulative = flows.cumsum().to_numpy()
    positive = np.flatnonzero(cumulative[start:] >= 0)
    return float(start + positive[0]) if len(positive) else np.inf


def evaluate(cashflows: pd.DataFrame, discount_rate: float) -> dict[str, float]:
    required = {"fcff", "fcfe", "cfads", "debt_service"}
    if cashflows.empty or not required.issubset(cashflows.columns):
        raise ValueError("cashflows must be non-empty and contain FCFF, FCFE, CFADS and debt service")
    if discount_rate < 0:
        raise ValueError("discount_rate must be non-negative")
    fcff = cashflows["fcff"].astype(float).reset_index(drop=True)
    fcfe = cashflows["fcfe"].astype(float).reset_index(drop=True)
    service = cashflows["debt_service"].astype(float).reset_index(drop=True)
    cfads = cashflows["cfads"].astype(float).reset_index(drop=True)
    valid = service > 0
    return {
        "project_npv": float(npf.npv(discount_rate, fcff)),
        "project_irr": float(npf.irr(fcff)) if (fcff.gt(0).any() and fcff.lt(0).any()) else np.nan,
        "equity_npv": float(npf.npv(discount_rate, fcfe)),
        "equity_irr": float(npf.irr(fcfe)) if (fcfe.gt(0).any() and fcfe.lt(0).any()) else np.nan,
        "project_payback_years": _payback(fcff),
        "project_discounted_payback_years": _payback(fcff / (1 + discount_rate) ** np.arange(len(fcff))),
        "equity_payback_years": _payback(fcfe),
        "min_dscr": float((cfads[valid] / service[valid]).min()) if valid.any() else np.inf,
        "peak_funding_need": float(-fcfe.cumsum().min()),
    }


def build_annual_model(assumptions: dict[str, pd.DataFrame | pd.Series], scenario: str) -> pd.DataFrame:
    general = assumptions["general"]
    if scenario not in assumptions["scenarios"].index:
        raise ValueError(f"unknown scenario: {scenario}")
    sc = assumptions["scenarios"].loc[scenario]
    start = int(general["start_year"])
    end = int(general["end_year"])
    opening = int(general["opening_year"]) + int(sc["delay_years"])
    years = np.arange(start, end + 1)
    frame = pd.DataFrame({"year": years})
    capex_source = assumptions["capex"].copy()
    capex_source["amount_rub"] *= float(sc["capex_multiplier"])
    capex_source["year"] += int(sc["delay_years"])
    total_capex = capex_source["amount_rub"].sum()
    if total_capex <= 0:
        raise ValueError("capex must be positive")
    capex_source["capex_share"] = capex_source["amount_rub"] / total_capex
    frame = frame.merge(capex_source[["year", "amount_rub", "capex_share"]], on="year", how="left").fillna({"amount_rub": 0.0, "capex_share": 0.0})
    frame = frame.rename(columns={"amount_rub": "capex"})
    operation = frame["year"] >= opening
    years_since_opening = frame["year"] - opening
    ramp = np.select([years_since_opening == 0, years_since_opening == 1, years_since_opening >= 2], [0.6, 0.85, 1.0], default=0.0)
    demand_factor = ramp * float(sc["demand_multiplier"])
    stabilized_revenue = assumptions["revenue"]["amount_rub"].sum()
    frame["revenue"] = stabilized_revenue * demand_factor
    opex = pd.Series(0.0, index=frame.index)
    for row in assumptions["opex"].itertuples(index=False):
        if row.driver_type == "revenue_share":
            annual = row.amount_rub * demand_factor
        elif row.driver_type == "fixed":
            annual = row.amount_rub * operation.astype(float)
        else:
            raise ValueError(f"unknown driver_type: {row.driver_type}")
        opex += annual * float(sc["opex_multiplier"])
    frame["opex"] = opex
    frame["ebitda"] = frame["revenue"] - frame["opex"]
    tax = assumptions["tax"]
    depreciation = float(general["resort_capex"]) * float(sc["capex_multiplier"]) / float(tax["depreciation_years"])
    frame["depreciation"] = np.where(operation, depreciation, 0.0)
    frame["profit_tax"] = np.maximum(frame["ebitda"] - frame["depreciation"], 0) * float(tax["profit_tax_rate"])
    frame["nwc"] = frame["revenue"] * float(tax["nwc_share"])
    frame["delta_nwc"] = frame["nwc"].diff().fillna(frame["nwc"])
    frame["maintenance_capex"] = np.where(operation, float(general["maintenance_capex"]), 0.0)
    financing = assumptions["financing"]
    draw_years = capex_source["year"].tolist()
    draw_weights = capex_source["capex_share"].tolist()
    debt_draw = pd.Series(float(financing["debt_total"]) * np.array(draw_weights))
    schedule = debt_schedule(debt_draw, float(financing["debt_rate"]), int(financing["debt_grace"]), int(financing["debt_tenor"]))
    schedule.index = draw_years[0] + schedule.index
    for column in ["draw", "interest", "principal", "debt_service", "closing"]:
        target = {"draw": "debt_draw", "debt_service": "debt_service"}.get(column, f"debt_{column}")
        frame[target] = frame["year"].map(schedule[column]).fillna(0.0)
    frame["public_grant"] = frame["capex_share"] * float(financing["public_grant"])
    frame["fcff"] = frame["ebitda"] - frame["profit_tax"] - frame["capex"] - frame["maintenance_capex"] - frame["delta_nwc"]
    frame["fcfe"] = frame["fcff"] + frame["debt_draw"] + frame["public_grant"] - frame["debt_service"]
    frame["cfads"] = frame["ebitda"] - frame["profit_tax"] - frame["maintenance_capex"] - frame["delta_nwc"]
    frame["dscr"] = frame["cfads"] / frame["debt_service"].replace(0, np.nan)
    frame["scenario"] = scenario
    return frame
