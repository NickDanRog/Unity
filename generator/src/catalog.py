"""Loading and filtering the bundled HYG stellar catalog.

See data/catalogs/README.md for the catalog's provenance, license, and a
description of relevant columns.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "catalogs" / "hyg_v42.csv.gz"


def load_catalog(path: Path = DEFAULT_CATALOG_PATH) -> pd.DataFrame:
    df = pd.read_csv(path, compression="gzip", low_memory=False)
    # Exclude Sol itself (id 0, dist 0) and rows with missing/dubious distance
    # (HYG flags these with dist >= 100000).
    df = df[(df["id"] != 0) & (df["dist"] < 100000)].copy()
    return df


def stars_in_box(df: pd.DataFrame, center_pc: tuple[float, float, float], half_side_pc: float) -> pd.DataFrame:
    """Filter catalog stars whose Sol-centric equatorial Cartesian (x,y,z), in
    parsecs, fall within an axis-aligned cube centered at center_pc."""
    cx, cy, cz = center_pc
    mask = (
        (df["x"] >= cx - half_side_pc) & (df["x"] <= cx + half_side_pc)
        & (df["y"] >= cy - half_side_pc) & (df["y"] <= cy + half_side_pc)
        & (df["z"] >= cz - half_side_pc) & (df["z"] <= cz + half_side_pc)
    )
    return df[mask].copy()
