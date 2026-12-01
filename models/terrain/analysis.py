from __future__ import annotations

import numpy as np


def slope_degrees(dem: np.ndarray, cell_size_x: float, cell_size_y: float) -> np.ndarray:
    if dem.ndim != 2 or min(dem.shape) < 2:
        raise ValueError("DEM must be a 2D array with at least 2 cells per axis")
    if cell_size_x <= 0 or cell_size_y <= 0:
        raise ValueError("cell sizes must be positive")
    dz_dy, dz_dx = np.gradient(dem, cell_size_y, cell_size_x)
    return np.degrees(np.arctan(np.hypot(dz_dx, dz_dy)))


def terrain_summary(dem: np.ndarray, cell_size_x: float, cell_size_y: float) -> dict[str, float]:
    if np.isnan(dem).all():
        raise ValueError("DEM contains no valid elevations")
    slopes = slope_degrees(dem, cell_size_x, cell_size_y)
    valid = np.isfinite(slopes)
    return {
        "elevation_min_m": float(np.nanmin(dem)),
        "elevation_max_m": float(np.nanmax(dem)),
        "elevation_mean_m": float(np.nanmean(dem)),
        "slope_mean_deg": float(np.nanmean(slopes)),
        "slope_p95_deg": float(np.nanpercentile(slopes, 95)),
        "slope_max_deg": float(np.nanmax(slopes)),
        "slope_over_15_share": float(np.mean(slopes[valid] > 15)),
        "slope_over_25_share": float(np.mean(slopes[valid] > 25)),
        "slope_over_35_share": float(np.mean(slopes[valid] > 35)),
        "dem_nan_share": float(np.isnan(dem).mean()),
    }
