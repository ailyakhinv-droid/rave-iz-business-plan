#!/usr/bin/env python3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def main() -> None:
    capex = pd.read_csv(ROOT / "data" / "assumptions" / "capex.csv")
    base = capex[capex["assumption_id"].isin(["CAPX-001", "CAPX-002"])].copy()
    shares = {2026: 0.20, 2027: 0.45, 2028: 0.35}
    schedule = base.merge(pd.DataFrame({"year": list(shares), "share": list(shares.values())}), how="cross")
    schedule["amount_rub"] = schedule["amount_rub"] * schedule["share"]
    staff = pd.read_csv(ROOT / "data" / "assumptions" / "staffing.csv")
    payroll = (staff["fte"] * staff["monthly_salary_rub"] * staff["months"]).sum()
    opex_inputs = pd.read_csv(ROOT / "data" / "assumptions" / "opex.csv")
    insurance_rate = float(opex_inputs.loc[opex_inputs["assumption_id"] == "OPX-006", "value"].iloc[0])
    revenue = 2_405_630_000
    opex = pd.DataFrame([
        ("payroll", payroll),
        ("insurance", payroll * insurance_rate),
        ("asset_operations", revenue * 0.18),
        ("management", revenue * 0.10),
        ("marketing", revenue * 0.10),
        ("flagship_event_direct", 4 * 25_000_000),
        ("regular_event_direct", 12 * 5_000_000),
    ], columns=["cost_block", "amount_rub"])
    OUT.mkdir(exist_ok=True)
    schedule.to_csv(OUT / "capex_by_phase.csv", index=False)
    opex.to_csv(OUT / "opex_base.csv", index=False)
    print(f"CAPEX: {schedule['amount_rub'].sum():,.0f}; OPEX: {opex['amount_rub'].sum():,.0f}")


if __name__ == "__main__":
    main()
