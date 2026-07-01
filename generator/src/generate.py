"""CLI entry point: generate a region ("sector") of space and write it as JSON.

Example (Sector 042, per PROJECT.md):

    python src/generate.py \
        --sector-id sector_042 --name "Sector 042" \
        --center-l 135 --center-b 0 --center-distance-ly 120 \
        --size-ly 20 --seed 42 \
        --output ../data/sectors/sector_042.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

import catalog
import sector
import schema


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sector-id", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--center-l", type=float, required=True, help="Galactic longitude of region center, degrees")
    parser.add_argument("--center-b", type=float, required=True, help="Galactic latitude of region center, degrees")
    parser.add_argument("--center-distance-ly", type=float, required=True, help="Distance from Sol, light years")
    parser.add_argument("--size-ly", type=float, default=20.0, help="Cube side length, light years (default: 20, a Star Trek 'sector')")
    parser.add_argument("--shape", default="cube", choices=["cube"])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--catalog", type=Path, default=catalog.DEFAULT_CATALOG_PATH)
    args = parser.parse_args(argv)

    region = sector.Region(
        name=args.name,
        shape=args.shape,
        size_ly=args.size_ly,
        center_l_deg=args.center_l,
        center_b_deg=args.center_b,
        center_distance_ly=args.center_distance_ly,
    )

    print(f"Loading catalog from {args.catalog} ...", file=sys.stderr)
    df = catalog.load_catalog(args.catalog)

    print(f"Building sector '{args.name}' (seed={args.seed}) ...", file=sys.stderr)
    built = sector.build_sector(region, df, seed=args.seed)
    print(f"  real stars in volume: {len(built['real_stars'])}", file=sys.stderr)
    print(f"  procedural systems to fill: {len(built['procedural_systems'])}", file=sys.stderr)

    rng = np.random.default_rng(args.seed + 1)  # separate stream from star-population sampling
    print("Generating planetary systems (this runs an N-body relaxation per system) ...", file=sys.stderr)
    stars = sector.finalize_sector(built, rng)

    output_data = schema.assemble_sector(args.sector_id, args.name, args.seed, region, stars)

    problems = schema.validate_sector(output_data)
    if problems:
        print("Schema validation problems:", file=sys.stderr)
        for p in problems[:20]:
            print(f"  - {p}", file=sys.stderr)
        if len(problems) > 20:
            print(f"  ... and {len(problems) - 20} more", file=sys.stderr)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, default=lambda o: float(o) if hasattr(o, "item") else str(o))

    print(f"Wrote {len(stars)} star systems to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
