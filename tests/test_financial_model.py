import numpy as np
import pandas as pd
import pytest

from models.financial_model import build_annual_model, evaluate


def test_evaluate_irr_zeroes_npv_and_payback():
    flows = pd.DataFrame({
        "fcff": [-100.0, 50.0, 60.0],
        "fcfe": [-100.0, 50.0, 60.0],
        "cfads": [0.0, 50.0, 60.0],
        "debt_service": [0.0, 0.0, 0.0],
    })
    result = evaluate(flows, 0.10)
    assert result["project_npv"] == pytest.approx(-100 + 50 / 1.1 + 60 / 1.1**2)
    assert result["project_irr"] == pytest.approx(0.063941, abs=1e-4)
    assert evaluate(flows, result["project_irr"])["project_npv"] == pytest.approx(0, abs=1e-6)
    assert result["project_payback_years"] == 2
    assert result["min_dscr"] == np.inf


def test_evaluate_rejects_empty_flows():
    with pytest.raises(ValueError):
        evaluate(pd.DataFrame({"fcff": [], "fcfe": [], "cfads": [], "debt_service": []}), 0.1)


def test_annual_model_has_no_revenue_before_opening_and_balances_funding(base_assumptions):
    frame = build_annual_model(base_assumptions, "base")
    opening = int(base_assumptions["general"].loc["opening_year"])
    before = frame[frame["year"] < opening]
    assert (before["revenue"] == 0).all()
    expected = -13_500_000_000 * before["capex_share"] - before["debt_service"]
    assert before["fcfe"].equals(expected)
    assert frame["capex"].sum() == pytest.approx(33_500_000_000)
    assert frame["debt_closing"].min() >= 0


def test_delay_shifts_revenue_and_combined_stress_does_not_improve_npv(base_assumptions):
    base = build_annual_model(base_assumptions, "base")
    delay = build_annual_model(base_assumptions, "launch_delay")
    stress = build_annual_model(base_assumptions, "combined")
    opening = int(base_assumptions["general"].loc["opening_year"])
    assert base.loc[base["year"] == opening, "revenue"].iloc[0] > 0
    assert delay.loc[delay["year"] == opening, "revenue"].iloc[0] == 0
    assert evaluate(delay, 0.12)["project_payback_years"] != 0
    assert evaluate(stress, 0.12)["project_npv"] <= evaluate(base, 0.12)["project_npv"]
