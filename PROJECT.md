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
      constellations.py        # IAU constellation genitive table + star naming/designation helpers
      sector.py               # region geometry, coordinate transforms, hybrid star placement
      planetary.py            # planetary system generation + rebound N-body relaxation
      trek_classes.py          # Star Trek-style planetary/moon classification (A-Q, I/J)
      nomenclature.py          # Roman numeral / letter designation helpers for planet & moon names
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
      "name": "34 Cygni",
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
            "name": "I",
            "type": "terrestrial | sub_neptune | gas_giant | ice_giant | dwarf_planet",
            "a_au": 1.0,
            "e": 0.0167,
            "inc_deg": 0.5,
            "period_days": 365.25,
            "mass_earth": 1.0,
            "radius_earth": 1.0,
            "planetary_class": {
              "code": "M",
              "title": "Terrestrial",
              "description": "Geologically active worlds with rocky surfaces and abundant surface water...",
              "lifeforms": "any",
              "placement_note": null
            },
            "moons": [
              {
                "id": "m0", "name": "I-A", "mass_earth": 0.012, "radius_earth": 0.27, "orbit_radius_au": 0.0026, "period_days": 27.3,
                "planetary_class": { "code": "D", "title": "Dwarf Planet (Spherical) or Planetoid (Non-spherical)", "description": "...", "lifeforms": "Extremophiles only", "placement_note": null }
              }
            ]
          }
        ],
        "belts": [
          { "id": "belt-main", "type": "asteroid_belt", "inner_au": 2.4, "outer_au": 3.0 }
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

## Naming scheme (`generator/src/constellations.py`, `sector.py`)

Every star system gets a real-astronomy-style `name` — no bare internal ids
(`s-hyg-0000`, `s-0002`) are ever surfaced as a display name. Two priority
chains, both implemented in `constellations.py` + `sector.py`:

**Real HYG catalog stars** (`_resolve_real_star_name` in `sector.py`):
1. IAU `proper` name if present (e.g. "Sirius") — rare, ~0.45% of the catalog.
2. Cleaned Bayer/Flamsteed designation (`constellations.clean_bf_designation`)
   if present (~2.8% of the catalog) — HYG's raw `bf` field is irregular
   (`"70    Oph"`, `"79Zet UMa"`, `"Phi2Lup"`, and multi-star forms like
   `"65Xi 1Cet"`) and parsed against the known set of 88 IAU abbreviations
   (some are mixed-case, e.g. `UMa`, `CVn`, `PsA` — a case-pattern regex
   isn't enough). Normalized to "\<number\> \<genitive constellation\>" style
   (e.g. "70 Ophiuchi"); if a star has both a Flamsteed number and a Bayer
   letter, the number wins for consistency with the procedural scheme below.
   Verified: 3,040/3,040 real `bf` values parse without error.
3. `"HIP {number}"` (Hipparcos catalog) — covers ~98% of the catalog.
4. `"HD {number}"` (Henry Draper catalog) — covers the remaining gap.
5. `"HYG {internal catalog id}"` — the ~1.47% (1,604/109,400) of real stars
   with none of the above. Deliberately kept distinct from the procedural
   scheme below, to signal "this is a real but obscure star" rather than an
   invented one.

**Procedurally generated stars** (`generate_procedural_systems` in
`sector.py`): since these have no real catalog basis, a name is invented:
1. The star's absolute Sol-centric position is computed (`region.center_pc`
   + the star's offset), and `constellations.constellation_for_position`
   (wrapping `astropy.coordinates.get_constellation`) determines which of
   the 88 IAU constellations it would appear in as seen from Earth — a small
   sector subtends a tiny patch of sky, so most/all procedural stars in one
   sector typically land in the same one or two neighboring constellations
   (verified: a 40 ly stress-test sector at 30 ly from Sol put 164 stars
   across a handful of neighboring constellations with zero name collisions).
2. `constellations.DesignationRegistry` hands out a Flamsteed-style number
   within that constellation, stepping by a random small gap (not a strict
   +1) so a constellation with many stars in one sector doesn't read as an
   obviously mechanical "1, 2, 3, 4..." run. The registry is seeded from real
   catalog stars' genuine parsed Flamsteed numbers first, so an invented
   number never collides with a real one in the same sector/constellation.
3. Uses its own independent RNG stream (`np.random.default_rng([seed, 1])`,
   separate from the main star-population-sampling stream) — naming is
   purely additive/cosmetic and must never perturb star positions,
   properties, or planetary systems for a given seed.

**Explicit non-goals / scope cuts**: binary companion stars remain unnamed
(no name/id field for them at all yet); planet ids (`p0`, `p1`...) and moon
ids (`m0`...) are untouched, simple sequential ids not derived from the
star's name; no fabricated secondary catalog numbers (fake HD/HIP) are
invented for procedural stars; Flamsteed numbers are assigned in generation
order, not true right-ascension order (a minor authenticity simplification —
real Flamsteed numbering is RA-ordered within a constellation). The
`IAU_CONSTELLATION_GENITIVE` table is standard IAU reference data, not
derived from HYG — no additional CC BY-SA attribution implications beyond
what's already in `data/catalogs/README.md`.

## Planetary classification scheme (`generator/src/trek_classes.py`)

Every planet and moon gets a fictional, non-scientific Star Trek-style class
(letter codes A-Q for terrestrial-style worlds, I/J for gaseous worlds),
layered on top of — and never changing — the existing physical generation.
`type` (terrestrial/sub_neptune/gas_giant/ice_giant/dwarf_planet) still
drives all mass/radius/moon-rate/zone-weighting logic exactly as before;
`planetary_class` is a pure, deterministic derived/display field computed
from properties that already exist (orbital zone relative to the frost
line/habitable zone, mass tier, star age, eccentricity).

**Source**: the class titles/descriptions/lifeforms are transcribed
verbatim from a user-authored reference doc (`.claude/planet_classes.md`,
which lives in a gitignored directory and isn't committed as-is —
`trek_classes.py` is its canonical tracked home going forward; two obvious
typos in the source — "start's" → "star's", "fluctuatez" → "fluctuates" —
were silently corrected during transcription).

**Type-identity mapping (gaseous worlds)**: `gas_giant` → Class I (Gas
Supergiant) always; `ice_giant` and `sub_neptune` → Class J (Gas Giant)
always. This is a `type`-identity mapping, not a live diameter check — it
works because `gas_giant`'s radius formula in `planetary.py` sits right at/
above the real 140,000 km Class I/J threshold almost regardless of mass,
while `ice_giant` stays well under it. `sub_neptune` extends the Class J
bucket downward (the doc gives J no lower bound). An informal
`placement_note` ("Hot Giant" if inside the habitable zone, "Ice Giant" if
past the frost line) is computed alongside J.

**Decision tree (terrestrial/dwarf_planet types)**, first match wins:
1. `e > 0.3` → Class Q (Variable), overriding everything below. Moons have
   no eccentricity field today, so **Class Q is planet-only in practice**.
2. `type == dwarf_planet` → Class D (matches the doc's explicit Pluto
   example).
3. For moons only: `radius_earth < 0.15` → Class D (most generated moons
   are much smaller than Luna; this routes the majority there, matching the
   doc's "most often found as moons" framing, while letting rare
   Luna-or-bigger moons fall through to the full tree).
4. Age gate: `age_gyr < 1.0` → young tree (A/B/C/E); else → mature tree
   (F/G/H/K/L/M/N/O/P). Real HYG catalog stars have no real age data
   (`age_gyr: None`) and default to a nominal 5.0 Gyr (mature) — consistent
   with how `metallicity_fe_h` already defaults to 0.0 for them.
5. **Young tree**: outside the frost line → C (Geoinactive); within the
   frost line and `age_gyr < 0.1` ("still actively forming") → E
   (Geoplastic); else `mass_earth < 0.5` → A (Geothermal), else → B
   (Geomorteus). E is distinguished by a very-young age sub-threshold rather
   than mass, matching the doc's "transitional...eventually transforms"
   framing (an early draft tried a mass-based split and put E backwards
   relative to its own "small" description — fixed before implementation).
6. **Mature tree**: within the habitable zone → L (Limited) if in the outer
   25% of the zone by fraction, else O (Pelagic) if `mass_earth >= 1.8`, else
   M (Terrestrial). Past the frost line → P (Aquarian) if `mass_earth <
   0.5`, else K (Adaptable, + `placement_note: "Transjovian"`). Within the
   frost line but outside the habitable zone → G (Geocrystalline) if
   `mass_earth >= 1.8`; **H (Barren) if `mass_earth < 0.5`** (a deliberate
   carve-out — an early draft left H mathematically unreachable since every
   zone bucket was otherwise claimed by another class; H's "very thin
   atmosphere" trait fits low-gravity bodies better than F/G/N's more
   geologically-active profiles); otherwise N (Reducing) in the hotter
   sub-band, F (Geometallic) in the cooler sub-band.

Class F deliberately ignores stellar metallicity (real catalog stars lack
that data; weighting by it would make real vs. procedural systems behave
inconsistently). Mass-tier thresholds (0.5/1.8 Earth masses), the moon
Class-D radius cutoff (0.15 Earth radii), and several zone tie-breaks (e.g.
M vs. O, F vs. G vs. N) are implementation judgment calls — the source doc
gives no numeric bounds for any class and several classes share identical
"anywhere" placement text. See `trek_classes.py` for the exact constants;
they're tunable without restructuring the tree.

No new randomness is introduced anywhere in this scheme — every branch above
resolves deterministically from already-generated values, so it needs no
isolated RNG stream (unlike the naming overhaul) and cannot perturb
positions/masses/orbits when a sector is regenerated. Verified: regenerating
`sector_042.json` produced a diff containing *only* new `planetary_class`
fields (and the `generated_at` timestamp) — every other field, at every
level, was byte-identical.

**Info panel display**: the full `description`/`lifeforms` text is not shown
inline in the planet/moon info panel table — only the class code/title/
placement_note. Hovering the "Class" row reveals a popover (anchored to the
left of the info panel) with two labeled sections, "Details on planetary
class" (description) and "Potential lifeforms" (lifeforms).

## Planet & moon nomenclature (`generator/src/nomenclature.py`)

Planets and moons get a human-facing `name` field (separate from their
internal `id`, which is unchanged and keeps driving all cross-references):

- **Planets** are named by orbital order from the star using Roman numerals
  — the closest planet is "I", the second "II", and so on (e.g. the display
  name for a planet is `{star name} {roman numeral}`, such as "10
  Cassiopeiae III"). Order comes directly from the existing `a_au`-sorted
  `bodies` list in `planetary.py` — no new sorting logic needed.
- **Moons** are named relative to their parent planet using alphabetical
  designations, ordered innermost-first: the closest moon of a planet is
  "A", the second "B", etc., producing a combined moon name like
  `{planet's roman numeral}-{letter}` (e.g. "45 Cassiopeiae II-A" for the
  closest moon of that system's second planet). This required a behavior
  change in `generate_moons()`: moons are now sorted by `orbit_radius_au`
  before their `id`s are assigned (previously `id`s were assigned in
  generation order, which had no particular relationship to distance) — a
  harmless internal reordering, verified via a regeneration diff that
  compared old vs. new moon sets by value (ignoring `id`/`name`) rather than
  by list position.
- `letter_designation()` follows spreadsheet-style bijective base-26 (A-Z,
  then AA, AB, ...) in case a planet ever has more than 26 moons (not
  expected given current moon-count rates, but handled defensively).
- Regenerating `sector_042.json` after this change was verified the same
  way as the classification change above: every field byte-identical except
  the new `name` fields (and moon list order, which is now
  distance-sorted — confirmed to contain the same set of moons by value).

## System-view zone visualization (habitable zone, asteroid belt, Kuiper belt)

The habitable zone and each belt render as a distinct annular band in the
system view, styled to be visually disambiguated at a glance:

| Zone | Outline color | Fill color |
|---|---|---|
| Habitable zone | `#41FF05` | `#144F00` |
| Asteroid belt | `#995300` | `#613100` |
| Kuiper belt | `#003D8A` | `#011D40` |

Each band is a filled ring (high opacity, ~55%, so it reads as a solid zone
rather than a faint tint) plus two separate outline circles at the inner and
outer radius, in `viewer/src/systemView.ts`'s `createZoneRing()` helper —
shared by the habitable-zone and belt rendering paths rather than duplicated.
Colors live in `viewer/src/colors.ts` (`colorForZoneKind`).

Belts now carry a `type: "asteroid_belt" | "kuiper_belt"` field
(`generator/src/planetary.py`) so the viewer doesn't need to infer the kind
from the `id` string — `belt-main` (near the frost line) is always
`asteroid_belt`, `belt-outer` (the outer/scattered-disk zone) is always
`kuiper_belt`.

**Hover behavior**: hovering any zone/belt band (the filled ring, not just
its edge) shows a tooltip with a short description, the start/end distance
from the star (`inner_au`/`outer_au`), and the band's radial width
(`outer_au - inner_au`, labeled "Radius" per the request — this is the belt's
*thickness*, not a single circular radius, since an annulus doesn't have one).
This reuses the same floating-tooltip element as the sector view's star
hover (`#star-tooltip` in `viewer/src/main.ts`), generalized to branch on
the current view (sector → star hover, system → zone hover) rather than
adding a second tooltip element. Zone meshes are added to the same
`pickableMeshes` array used for click targets; verified this doesn't break
clicking planets/moons that sit visually inside a zone band, since a
planet/moon's sphere always renders slightly closer to the camera than the
flat zone plane at the same screen position and wins the raycast depth sort.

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
- [x] Viewer round 2 (user-requested): exact per-class star colors
      (`viewer/src/colors.ts`), neutron star/black hole rendered as a
      white-outlined sphere over a colored interior (`viewer/src/starMesh.ts`,
      using a `BackSide` outline sphere so it doesn't just occlude the
      interior), star size now scales more distinctly with real
      `radius_solar` in both views (`viewer/src/sizes.ts`), and sector-view
      hover-over tooltips showing star summary info (`viewer/src/main.ts`)
- [x] Star naming/nomenclature overhaul (user-requested): every star gets a
      real-astronomy-style name instead of a bare internal id — see the
      "Naming scheme" section above for the full priority chains
      (`generator/src/constellations.py`, `sector.py`). Verified against the
      full 109,400-row catalog (0 crashes) and a 164-star stress-test sector
      (0 name collisions). `sector_042.json` regenerated — confirmed
      byte-identical star positions/properties/planets versus the prior
      version (only `name` fields and `generated_at` changed).
- [x] Star Trek planetary classification system (user-requested): every
      planet and moon gets a fictional class (A-Q/I/J) via a new
      `generator/src/trek_classes.py` module — see the "Planetary
      classification scheme" section above for the full tree, the two fixes
      applied during planning (Class H's unreachability, Class E's backwards
      mass tie-break), and the judgment calls involved. `age_gyr` now threads
      through `generate_planetary_system()`. Viewer shows the classification
      in the info panel for both planets and moons (moons are clickable for
      the first time — `viewer/src/systemView.ts` pickable-meshes fix).
      `sector_042.json` regenerated and verified field-for-field identical
      except for the new `planetary_class` additions.
- [x] Planet/moon nomenclature (user-requested): planets are now named by
      Roman numeral orbital order ("10 Cassiopeiae III"), moons by
      alphabetical designation relative to their parent planet
      ("45 Cassiopeiae II-A") — see the "Planet & moon nomenclature" section
      above (`generator/src/nomenclature.py`). Moons are now sorted by
      `orbit_radius_au` before id/name assignment. The info panel's
      Description/Lifeforms fields for planetary class moved from always-
      visible table rows to a hover-triggered popover on the "Class" row
      (`viewer/src/main.ts`), labeled "Details on planetary class" and
      "Potential lifeforms" per the user's spec. Verified live in-browser
      (Roman numeral headers, hover popover) and via a regeneration diff
      (byte-identical except new `name` fields and distance-sorted moon
      order). Follow-up: the planetary-class value in the info panel now
      has a dotted underline (`viewer/src/style.css`) as a visual affordance
      that it's hoverable.
- [x] Zone/belt visualization (user-requested): habitable zone, asteroid
      belt, and Kuiper belt each get distinct outline/fill colors and a
      hover tooltip (description + start/end AU + radial width) — see the
      "System-view zone visualization" section above. Belts gained a
      `type` field (`generator/src/planetary.py`) to distinguish asteroid
      vs. Kuiper belts without string-matching ids. Verified live in-browser
      for all three zone kinds on a system with both belts present, and
      confirmed planet/moon clicking still works correctly with zone meshes
      added to the pickable-objects list.

## Known limitations / follow-ups (not yet requested by user, just noted)

- Planet (and now moon) click targets are visually tiny at default
  system-view zoom — hard to click precisely without zooming in first, and
  moons are smaller/closer-packed than planets so this is more pronounced
  for them. Could enlarge the raycast hit-area independent of visual size.
- Mouse-wheel zoom (OrbitControls) does work (confirmed across several
  testing sessions) — the earlier note about it "not responding" was a
  testing-tool artifact (the CLI driver needs a `--` before a negative wheel
  delta, e.g. `mousewheel -- 0 -500`, or it misparses the argument), not an
  app bug. Drag-to-orbit still hasn't been separately verified.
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

- **Naming** (`constellations.py`, `sector.py`): see the dedicated "Naming
  scheme" section above — Flamsteed-number + genitive-constellation style for
  procedural stars, real catalog priority chain (proper/Bayer-Flamsteed/
  HIP/HD/HYG-id) for real stars, numbers assigned in generation order (not
  true right-ascension order), no fabricated secondary catalog numbers.
- **Planetary classification** (`trek_classes.py`): see the dedicated
  "Planetary classification scheme" section above. Fictional, non-scientific
  — a derived/display layer, not new physics. Mass-tier thresholds, the moon
  Class-D radius cutoff, and several zone tie-breaks (M vs. O, F vs. G vs.
  N) are implementation judgment calls, since the source doc gives no
  numeric bounds and several classes share identical "anywhere" placement
  text. Class Q (eccentricity-triggered) is planet-only in practice — moons
  have no eccentricity field in the current schema.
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
