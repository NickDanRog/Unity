# Unity — Star Trek Sector Generation & Viewer

Working title: **Unity**
Repo: https://github.com/NickDanRog/Unity.git

## Purpose

A tool for a Star Trek-setting space exploration game that procedurally generates
astrophysically realistic regions of space and renders them in a standalone,
web-based 3D viewer. The generator is parameterized (location, size, seed) so it
can produce multiple regions over time, not just a single fixed map.

This file is the living project record — read it first after any context
compaction. Update it whenever a decision changes or a phase completes.

## Core decisions (as agreed with user, 2026-07-01)

| Topic | Decision |
|---|---|
| Region shape (v1) | Star Trek "sector": cube, 20 ly per side (8,000 ly³). Generator must support other sizes/shapes later — don't hardcode. |
| Star data source | **Hybrid**: real stars from the HYG catalog where they exist in-volume; procedurally generated stars fill the rest, using real statistical distributions (initial mass function, spectral type frequency, metallicity). |
| Canon fidelity | **Not** canon-anchored. Realistic astrophysics + Trek terminology (sector/quadrant, etc.), but not tied to specific canon systems (no forced Vulcan/Qo'noS placement). |
| Planetary systems | **Full realism**: statistical formation-zone placement (snow line, habitable zone, metallicity-based planet frequency) followed by N-body relaxation/validation (via `rebound`) to produce stable, physically plausible orbits. |
| Determinism | Seeded generation — same seed + parameters always reproduces the same region. |
| Tech stack | Python (generation/modeling) → JSON → Three.js (rendering). No shared runtime between the two. |
| Deployment | Static site. Generator is an offline/CLI tool; the viewer is a static bundle that loads a generated JSON file. No backend server for v1. |
| Viewer interactivity | Sector view (all stars, colored/sized by spectral type) with click-to-drill-down into a per-system view. |
| Orbit rendering | Static snapshot at a fixed epoch (orbit ellipses drawn, bodies placed at one point in time). No live time-propagation/animation in v1. |
| Python env | venv + pip + `requirements.txt`. |
| Frontend tooling | Vite + npm + Three.js. |
| Git | Local repo initialized, connected to the GitHub remote above (empty at time of connection). No pushes without explicit request. |

## Sector 042 (first generated region)

- Center point: ~120 light years from Sol, galactic longitude l=135°, galactic
  latitude b=0° (in the galactic plane). This direction was specified by the
  user as "rimward/spinward" — interpreted as: rimward = directly away from
  galactic center (l=180°), spinward = direction of galactic rotation (l=90°),
  split down the middle at l=135°.
- Extent: 20 ly cube centered on that point.
- Seed: **42**

## Directory layout

```
Unity/
  PROJECT.md                 # this file
  data/
    catalogs/                # bundled/downloaded HYG catalog data (raw real-star source)
    sectors/                 # generated output, one JSON per region (e.g. sector_042.json)
  generator/                 # Python generation engine
    requirements.txt
    src/
      constants.py             # physical constants, IMF/evolution/density parameters
      catalog.py              # HYG catalog loading/filtering (real stars in-volume)
      stellar.py              # procedural star property generation (IMF, spectral class, etc.)
      sector.py               # region geometry, coordinate transforms, hybrid star placement
      planetary.py            # planetary system generation + rebound N-body relaxation
      schema.py                # canonical data model (dataclasses) for JSON output
      generate.py              # CLI entry point
  viewer/                     # Vite + TypeScript + Three.js static frontend
    public/data/              # generated sector JSON files served statically
    src/
      main.ts                 # app entry: renderer/camera/controls, view switching, info panel
      sectorView.ts           # builds the sector-level starfield scene
      systemView.ts           # builds a per-system drill-down scene (orbits, HZ, belts, moons)
      types.ts                # TypeScript interfaces matching the generator's JSON schema
      colors.ts               # spectral type / planet type -> color mapping
      sizes.ts                # symbolic (non-literal) visual sizing helpers
```

## Data model (as implemented in `generator/src/schema.py`)

```jsonc
{
  "sector_id": "sector_042",
  "name": "Sector 042",
  "seed": 42,
  "schema_version": "0.1.0",
  "generator_version": "0.1.0",
  "generated_at": "ISO-8601 timestamp",
  "region": {
    "shape": "cube",
    "size_ly": 20,
    "center_galactic": { "l_deg": 135.0, "b_deg": 0.0, "distance_from_sol_ly": 120.0 }
  },
  "stars": [
    {
      "id": "s-0001",
      "name": null,
      "source": "hyg | procedural",
      "hyg_catalog_id": null,
      "position_ly": { "x": 0, "y": 0, "z": 0 },
      "stage": "main_sequence | giant | white_dwarf | neutron_star | black_hole",
      "spectral_type": "G2V",
      "mass_solar": 1.0,
      "zams_mass_solar": 1.0,
      "radius_solar": 1.0,
      "luminosity_solar": 1.0,
      "temperature_k": 5778,
      "age_gyr": 4.6,
      "metallicity_fe_h": 0.0,
      "multiplicity": "single | binary | multiple",
      "companions": [ /* same star-property fields, plus separation_au, eccentricity */ ],
      "planetary_system": {
        "habitable_zone_au": { "inner": 0.95, "outer": 1.67 },
        "bodies": [
          {
            "id": "p0",
            "type": "terrestrial | sub_neptune | gas_giant | ice_giant | dwarf_planet",
            "a_au": 1.0,
            "e": 0.0167,
            "inc_deg": 0.5,
            "period_days": 365.25,
            "mass_earth": 1.0,
            "radius_earth": 1.0,
            "moons": [
              { "id": "m0", "mass_earth": 0.012, "radius_earth": 0.27, "orbit_radius_au": 0.0026, "period_days": 27.3 }
            ]
          }
        ],
        "belts": [
          { "id": "belt-main", "inner_au": 2.4, "outer_au": 3.0 }
        ]
      }
    }
  ]
}
```

This reflects what `generator/src/schema.py` and `generator/src/sector.py`
actually produce as of v0.1.0 (see `data/sectors/sector_042.json` for a real
example). It can still evolve — update this block if the generator's output
shape changes.

## Status / next steps

- [x] Requirements gathering (data source, canon fidelity, tech stack, deployment,
      sector location/direction, catalog choice, physics depth, animation, env/tooling)
- [x] Repo initialized, remote connected (empty repo, no push yet)
- [x] Directory scaffold created
- [x] Python installed (3.12.10 via winget), venv created at `generator/.venv`,
      dependencies installed (numpy, scipy, astropy, pandas, rebound)
- [x] HYG catalog v4.2 downloaded and bundled at `data/catalogs/hyg_v42.csv.gz`
      (see `data/catalogs/README.md` for schema notes, license, attribution)
- [x] Implement procedural stellar generation (`stellar.py`)
- [x] Implement catalog loader (`catalog.py`)
- [x] Implement sector geometry + coordinate transforms (`sector.py`)
- [x] Implement planetary system generation + rebound relaxation (`planetary.py`)
- [x] Define canonical schema (`schema.py`) and CLI (`generate.py`)
- [x] Generated `data/sectors/sector_042.json` — 21 star systems (2 real HYG
      catalog stars + 19 procedural), each with a full planetary system
- [x] Scaffolded Vite + TypeScript + Three.js viewer in `viewer/`
- [x] Sector view rendering (stars as spheres, sized by radius, colored by
      spectral class/stage, sector boundary wireframe, click-to-select)
- [x] System drill-down view (star + orbit ellipses + habitable zone band +
      belts + planets + moons, info panel, back-to-sector navigation)
- [x] End-to-end verified in a real browser (Vite dev server + playwright-cli):
      sector view renders, click navigates to system view, back button
      returns to sector view, no console errors

## Known limitations / follow-ups (not yet requested by user, just noted)

- Planet click targets are visually tiny at default system-view zoom — hard
  to click precisely without zooming in first. Could enlarge the raycast
  hit-area independent of visual size.
- Mouse-wheel zoom (OrbitControls) didn't visibly respond in one automated
  test click sequence — worth double-checking interactively; drag-to-orbit
  was not separately tested.
- Only `sector_042.json` is wired up in the viewer (`SECTOR_JSON_URL` is
  hardcoded in `viewer/src/main.ts`). Loading/switching between multiple
  generated sectors would need a small picker UI.
- No automated test suite yet for either the generator or the viewer.

## How to run

Generator (regenerate or create a new sector):
```
cd generator
./.venv/Scripts/python.exe src/generate.py \
  --sector-id sector_042 --name "Sector 042" \
  --center-l 135 --center-b 0 --center-distance-ly 120 \
  --size-ly 20 --seed 42 \
  --output ../data/sectors/sector_042.json
```
(Then copy the output into `viewer/public/data/` for the viewer to serve it.)

Viewer (dev server):
```
cd viewer
npm run dev
```

## Modeling assumptions & scope cuts (generator v0.1.0)

These are the concrete choices baked into the current generator. They follow
from the decisions above but involved additional implementation-level
judgment calls — worth knowing if results look off or need tuning. All are in
`generator/src/`.

- **IMF & main-sequence relations** (`stellar.py`): Kroupa (2001) piecewise
  IMF (0.08–50 Msun) via inverse-transform sampling. Mass→luminosity and
  mass→radius use standard piecewise power-law textbook approximations
  (Carroll & Ostlie-style), not a tabulated/interpolated empirical grid.
- **Stellar evolution** (`stellar.py`): simplified, not a real isochrone
  model. Age is sampled from a flat 0–10 Gyr disk approximation (capped
  relative to a star's own main-sequence lifetime); main-sequence lifetime =
  `10 Gyr * M^-2.5`. Past that lifetime: stars < 8 Msun pass through a giant
  phase (~10% of MS lifetime, radius/luminosity scaled up heuristically) then
  become white dwarfs (Kalirai et al. 2008 initial-final mass relation,
  degeneracy-pressure mass-radius scaling, a simple cooling-age-based Teff
  law). Stars 8–20 Msun become neutron stars (fixed 1.4 Msun, 12 km);
  stars > 20 Msun become black holes (mass = 24% of ZAMS mass, Schwarzschild
  radius).
- **Local stellar density** (`constants.py`): real value derived from the
  RECONS 10-parsec census (~373 systems / (4/3)π10³ pc³ ≈ 0.089
  systems/pc³), applied uniformly — no modeling of galactic density gradients
  or spiral-arm structure at this range from Sol.
  Sector 042 (230.6 pc³) → expected ~21 systems, matching the sparse-realism
  choice made earlier.
- **Multiplicity** (`sector.py`): 45% of procedural systems are multiple;
  companion masses independently redrawn from the same IMF, separations
  log-uniform 1–10,000 AU, eccentricity from a thermal-like distribution
  (√random). **Real catalog stars are not resolved into linked multi-row
  binary systems** — each HYG row becomes its own system entry; a `comp > 1`
  flag is recorded as `multiplicity: "multiple"` but companions aren't listed.
- **Planets are only generated around each system's primary star** — not
  around binary/multiple companions. Scope cut for v1; circumbinary/S-type
  dynamics are a materially harder modeling problem.
- **Planet occurrence** (`planetary.py`): zone-based Poisson rates (hot/warm
  "habitable"/cool rocky, giant, outer), loosely inspired by Kepler-era
  occurrence-rate literature trends (more close-in planets around low-mass
  stars; giant-planet rate rising with stellar mass and metallicity) —
  illustrative rate constants tuned for plausibility, not fit to a specific
  published table.
- **Formation zones** use the star's *main-sequence* luminosity (not its
  current, possibly post-MS luminosity) since that's when the protoplanetary
  disk existed. Evolved stars (giant/white dwarf) have inner planets removed
  via a rough engulfment-radius cut (`1 AU * ZAMS_mass^0.3`). Neutron
  star/black hole hosts get no planets (assumed destroyed/ejected by the
  supernova).
- **N-body relaxation** (`planetary.py`): candidate planets are handed to
  `rebound` (WHFast integrator) with collision radii inflated to each body's
  Hill radius, integrated for `max(2000 yr, 500 × innermost period)`, and any
  pair that has a close encounter under that inflated radius is merged
  (mass/orbit-conserving). Final osculating elements after integration are
  what's stored — this is a real (if short and simplified) N-body pass, not
  just hand-placed orbits, but it is not a long-term (Myr–Gyr) stability
  survey.
- **Moons**: Poisson-sampled count scaling with planet mass for gas/ice
  giants (small chance for terrestrials too), mass fraction and orbital
  radius (as a fraction of the planet's Hill radius) both drawn from broad
  log-uniform ranges rather than fit to real moon-system statistics.
- **Asteroid/debris belts** are zone markers (inner/outer AU bounds near the
  snow line and in the outer system), not individually simulated bodies.
- **Real catalog (HYG) stars**: age and metallicity aren't derivable from the
  catalog (would need isochrone fitting) and are left `null`/assumed solar
  (0.0) for zone-calculation purposes. Stage (main_sequence/giant/white_dwarf)
  is inferred from the catalog's spectral-type string (luminosity class
  suffix); temperature from color index via the Ballesteros (2012) B-V→Teff
  formula; mass is *estimated* by inverting the same mass-luminosity relation
  used for procedural stars.

## Open questions for user (not yet answered)

(none currently — all outstanding setup questions resolved as of 2026-07-01;
the modeling assumptions above are implementation-level choices made to keep
the project moving, not open questions, but flagged here in case any of them
should be revisited)
