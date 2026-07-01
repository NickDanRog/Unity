"""Top-level sector schema assembly and lightweight validation.

See PROJECT.md for the human-readable schema description. This module just
wraps the pieces produced by sector.py/planetary.py into the final JSON
structure and sanity-checks required fields before writing to disk.
"""
from __future__ import annotations

import datetime

SCHEMA_VERSION = "0.1.0"
GENERATOR_VERSION = "0.1.0"

REQUIRED_STAR_FIELDS = (
    "id", "name", "source", "position_ly", "stage", "spectral_type",
    "mass_solar", "luminosity_solar", "multiplicity", "companions",
    "planetary_system",
)


def assemble_sector(sector_id: str, name: str, seed: int, region, stars: list[dict]) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "generator_version": GENERATOR_VERSION,
        "sector_id": sector_id,
        "name": name,
        "seed": seed,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "region": {
            "shape": region.shape,
            "size_ly": region.size_ly,
            "center_galactic": {
                "l_deg": region.center_l_deg,
                "b_deg": region.center_b_deg,
                "distance_from_sol_ly": region.center_distance_ly,
            },
        },
        "stars": stars,
    }


def validate_sector(data: dict) -> list[str]:
    """Return a list of validation problems (empty list = OK)."""
    problems = []
    for key in ("schema_version", "sector_id", "seed", "region", "stars"):
        if key not in data:
            problems.append(f"missing top-level key: {key}")
    for i, star in enumerate(data.get("stars", [])):
        for field_name in REQUIRED_STAR_FIELDS:
            if field_name not in star:
                problems.append(f"star[{i}] ({star.get('id', '?')}) missing field: {field_name}")
    return problems
