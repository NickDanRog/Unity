# HYG Stellar Database (bundled catalog)

- File: `hyg_v42.csv.gz` (13,636,976 bytes, sha256 `5ca9431ff364c8002a4a3efa91b2b9296746aea1543374db4cb6b4fab049d601`)
- Source: https://codeberg.org/astronexus/hyg (current canonical home; the old
  GitHub repo `astronexus/HYG-Database` now just points here)
- Version: HYG v4.2, 119,626 stars (plus header row)
- License: CC BY-SA 4.0 — https://creativecommons.org/licenses/by-sa/4.0/
- Downloaded: 2026-07-01

## Notes for `generator/src/catalog.py`

- Load directly with pandas: `pd.read_csv("hyg_v42.csv.gz", compression="gzip")` — no need to keep an uncompressed copy in the repo.
- `dist` is in **parsecs** (1 pc = 3.26156 ly). A value >= 100000 means missing/dubious parallax — treat as unknown distance, not a real star at that range.
- `x`, `y`, `z` are Cartesian coordinates in **parsecs**, centered on Sol, in the
  equatorial frame (+X toward the vernal equinox at epoch 2000, +Z toward the
  north celestial pole, +Y toward RA 6h/Dec 0°). These will need to be
  transformed into the sector's local frame (built from the galactic l=135°,
  b=0° direction) in `sector.py`.
- `spect` gives spectral type where known; not all rows have one.
- Row 0 is Sol itself (`proper` = "Sol", dist = 0) — exclude it from sector
  population since it's the origin reference point, not a candidate star.

## Attribution

Per CC BY-SA 4.0, any redistribution of this data (or derivatives) must credit
the HYG Database project (astronexus) and remain under a compatible
share-alike license.
