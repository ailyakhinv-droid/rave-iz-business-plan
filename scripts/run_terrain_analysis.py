#!/usr/bin/env python3
import argparse
import json
import sys
import urllib.request
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.colors import LightSource
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from models.terrain.analysis import slope_degrees, terrain_summary

OUT = ROOT / "outputs"
DEM_URL = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N66_00_E065_00_DEM/Copernicus_DSM_COG_10_N66_00_E065_00_DEM.tif"
BOUNDS = (65.40, 66.90, 65.60, 67.02)


def real_dem() -> tuple[np.ndarray, float, float]:
    dem_dir = ROOT / "data" / "raw" / "dem"
    dem_dir.mkdir(parents=True, exist_ok=True)
    path = dem_dir / "Copernicus_DSM_COG_10_N66_00_E065_00_DEM.tif"
    if not path.exists():
        urllib.request.urlretrieve(DEM_URL, path)
    with rasterio.open(path) as src:
        with WarpedVRT(src, crs="EPSG:32641", resampling=Resampling.bilinear) as vrt:
            from rasterio.warp import transform_bounds
            bounds = transform_bounds("EPSG:4326", vrt.crs, *BOUNDS)
            window = from_bounds(*bounds, transform=vrt.transform)
            dem = vrt.read(1, window=window, masked=True).filled(np.nan)
            return dem, abs(vrt.transform.a), abs(vrt.transform.e)


def synthetic_dem() -> tuple[np.ndarray, float, float]:
    y, x = np.mgrid[0:100, 0:100]
    dem = 500 + 4 * x + 2 * y + 80 * np.sin(x / 12) * np.cos(y / 15)
    return dem, 30.0, 30.0


def save_map(dem: np.ndarray, slopes: np.ndarray) -> None:
    map_dir = OUT / "maps"
    map_dir.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), constrained_layout=True)
    elevation = axes[0].imshow(dem, cmap="terrain")
    axes[0].set_title("Высота, м (условная область скрининга)")
    fig.colorbar(elevation, ax=axes[0], shrink=0.75)
    hillshade = LightSource(azdeg=315, altdeg=45).hillshade(dem)
    axes[1].imshow(hillshade, cmap="gray")
    image = axes[1].imshow(slopes, cmap="magma", vmin=0, vmax=45, alpha=0.72)
    axes[1].set_title("Уклон, градусы")
    fig.colorbar(image, ax=axes[1], shrink=0.75)
    for ax in axes:
        ax.set_xticks([])
        ax.set_yticks([])
    fig.savefig(map_dir / "terrain_screening.png", dpi=180)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    dem, dx, dy = synthetic_dem() if args.synthetic else real_dem()
    result = terrain_summary(dem, dx, dy)
    result["status"] = "synthetic" if args.synthetic else "screening_only_not_site_boundary"
    result["crs"] = "EPSG:32641"
    result["source"] = "synthetic" if args.synthetic else DEM_URL
    OUT.mkdir(exist_ok=True)
    pd.DataFrame([result]).to_csv(OUT / "terrain_metrics.csv", index=False)
    (OUT / "terrain_metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    save_map(dem, slope_degrees(dem, dx, dy))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
