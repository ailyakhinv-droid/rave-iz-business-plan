import pandas as pd
import pytest

from models.debt import debt_schedule


def test_debt_schedule_amortizes_after_grace():
    schedule = debt_schedule(pd.Series([100.0], index=[0]), rate=0.10, grace_periods=1, tenor_periods=3)
    assert schedule.loc[0, "interest"] == pytest.approx(5.0)
    assert schedule.loc[0, "closing"] == pytest.approx(100.0)
    assert schedule.loc[1, "principal"] == pytest.approx(50.0)
    assert schedule.loc[1, "interest"] == pytest.approx(10.0)
    assert schedule.loc[2, "closing"] == pytest.approx(0.0)
    assert schedule["debt_service"].sum() == pytest.approx(120.0)


def test_zero_draws_produce_zero_debt():
    schedule = debt_schedule(pd.Series([0.0, 0.0]), rate=0.03, grace_periods=1, tenor_periods=5)
    assert (schedule.select_dtypes("number") == 0).all().all()


def test_principal_never_exceeds_balance():
    schedule = debt_schedule(pd.Series([100.0], index=[0]), rate=0, grace_periods=0, tenor_periods=10)
    assert schedule["closing"].min() >= 0
    assert schedule["principal"].sum() == pytest.approx(100)


def test_invalid_tenor_rejected():
    with pytest.raises(ValueError):
        debt_schedule(pd.Series([100.0]), rate=0.03, grace_periods=4, tenor_periods=4)
