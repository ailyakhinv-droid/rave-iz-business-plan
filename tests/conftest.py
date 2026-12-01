import pandas as pd
import pytest


@pytest.fixture
def base_assumptions():
    return {
        "general": pd.Series({
            "start_year": 2026,
            "end_year": 2052,
            "opening_year": 2029,
            "discount_rate": 0.12,
            "maintenance_capex": 150_000_000,
            "resort_capex": 22_500_000_000,
        }),
        "scenarios": pd.DataFrame([
            ("base", 1.0, 1.0, 1.0, 0),
            ("demand_down", 0.8, 1.0, 1.0, 0),
            ("capex_up", 1.0, 1.2, 1.0, 0),
            ("launch_delay", 1.0, 1.0, 1.0, 1),
            ("opex_up", 1.0, 1.0, 1.15, 0),
            ("combined", 0.8, 1.2, 1.15, 1),
        ], columns=["scenario", "demand_multiplier", "capex_multiplier", "opex_multiplier", "delay_years"]).set_index("scenario"),
        "revenue": pd.DataFrame({"stream": ["all"], "amount_rub": [2_405_630_000]}),
        "capex": pd.DataFrame({"year": [2026, 2027, 2028], "amount_rub": [6_700_000_000, 15_075_000_000, 11_725_000_000]}),
        "opex": pd.DataFrame([
            ("payroll", 1_020_000_000, "fixed"),
            ("insurance", 306_000_000, "fixed"),
            ("asset_operations", 433_013_400, "revenue_share"),
            ("management", 240_563_000, "revenue_share"),
            ("marketing", 240_563_000, "revenue_share"),
            ("events", 160_000_000, "fixed"),
        ], columns=["cost_block", "amount_rub", "driver_type"]),
        "financing": pd.Series({
            "debt_total": 9_000_000_000,
            "public_grant": 11_000_000_000,
            "debt_rate": 0.03,
            "debt_grace": 4,
            "debt_tenor": 15,
        }),
        "tax": pd.Series({"profit_tax_rate": 0.25, "nwc_share": 0.02, "depreciation_years": 20}),
    }
