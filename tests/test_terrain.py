import numpy as np
import pandas as pd
import pytest
from shapely.geometry import LineString

from models.terrain.analysis import slope_degrees, terrain_summary
from models.terrain.mountain_speed import adjust_graph


def test_flat_dem_has_zero_slope():
    dem = np.zeros((5, 5), dtype=float)
    assert np.allclose(slope_degrees(dem, 30, 30), 0)


def test_slope_uses_metric_cell_size():
    dem = np.tile(np.arange(5, dtype=float) * 3, (5, 1))
    assert np.allclose(slope_degrees(dem, 30, 30), np.degrees(np.arctan(0.1)), atol=1e-6)


def test_terrain_summary_rejects_all_nan():
    with pytest.raises(ValueError, match="DEM"):
        terrain_summary(np.full((3, 3), np.nan), 30, 30)


def test_terrain_summary_reports_threshold_shares():
    dem = np.tile(np.arange(5, dtype=float) * 30, (5, 1))
    result = terrain_summary(dem, 30, 30)
    assert result["elevation_max_m"] == 120
    assert result["slope_max_deg"] == pytest.approx(45)
    assert result["slope_over_35_share"] == 1


class FakeGraph:
    def __init__(self, edges):
        self.edges_gdf = edges
        self.updated = False

    def update_adjacency_matrix(self, weight):
        self.updated = weight == "time_min"


def graph():
    import geopandas as gpd
    edges = gpd.GeoDataFrame({
        "highway": ["primary"], "surface": [None], "tracktype": [None],
        "oneway": [False], "time_min": [1.0], "length_meter": [1000.0],
        "geometry": [LineString([(0, 0), (1000, 0)])],
    }, crs="EPSG:32641")
    return FakeGraph(edges)


def test_adjust_graph_flat_synthetic(monkeypatch):
    g = graph()
    monkeypatch.setattr("models.terrain.mountain_speed.sample_dem", lambda *args, **kwargs: np.zeros(5))
    adjusted, report = adjust_graph(g, params={"step_m": 250})
    assert adjusted.edges_gdf.loc[0, "time_min"] == pytest.approx(1.0, abs=0.01)
    assert adjusted.updated


def test_adjust_graph_rejects_missing_dem(monkeypatch):
    monkeypatch.setattr("models.terrain.mountain_speed.sample_dem", lambda *args, **kwargs: np.full(5, np.nan))
    with pytest.raises(ValueError, match="DEM"):
        adjust_graph(graph(), params={"step_m": 250})
