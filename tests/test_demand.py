import pandas as pd
import pytest

from models.demand import hotel_arrivals, monthly_demand, room_revenue


def test_source_revenue_arithmetic():
    assert 150_000 * 14_160 == 2_124_000_000
    assert 150_000 * 15_960 == 2_394_000_000


@pytest.mark.parametrize("occupancy,expected", [(0.65, 39_044.57142857143), (0.75, 45_051.42857142857)])
def test_hotel_arrivals_matches_source_capacity(occupancy, expected):
    result = hotel_arrivals(320, occupancy, 1.8, 3.5)
    assert result == pytest.approx(expected, abs=2)


def test_room_revenue_uses_available_room_nights():
    assert room_revenue(320, 0.65, 14_000) == pytest.approx(1_062_880_000)


def test_zero_rooms_returns_zero():
    assert hotel_arrivals(0, 0.65, 1.8, 3.5) == 0
    assert room_revenue(0, 0.65, 14_000) == 0


@pytest.mark.parametrize("rooms,occupancy,guests,nights", [(320, 0, 1.8, 3.5), (320, 1.1, 1.8, 3.5), (320, 0.65, 0, 3.5), (320, 0.65, 1.8, 0)])
def test_invalid_hotel_inputs_raise(rooms, occupancy, guests, nights):
    with pytest.raises(ValueError):
        hotel_arrivals(rooms, occupancy, guests, nights)


def test_monthly_demand_checks_seasonality_and_capacity():
    segments = pd.DataFrame({"segment": ["hotel"], "annual_visits": [1200]})
    seasonality = pd.DataFrame({"month": [1, 2], "share": [0.7, 0.3]})
    capacities = pd.DataFrame({"month": [1, 2], "max_visits": [800, 400]})
    result = monthly_demand(segments, seasonality, capacities)
    assert result["unconstrained_visits"].sum() == pytest.approx(1200)
    assert result["visits"].tolist() == [800, 360]
    assert result["capacity_shortfall"].tolist() == [40, 0]


def test_monthly_demand_rejects_incomplete_seasonality():
    with pytest.raises(ValueError, match="100%"):
        monthly_demand(
            pd.DataFrame({"segment": ["hotel"], "annual_visits": [1200]}),
            pd.DataFrame({"month": [1], "share": [0.9]}),
            pd.DataFrame({"month": [1], "max_visits": [1000]}),
        )
