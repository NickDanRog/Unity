"""Region geometry and hybrid (real + procedural) star system placement.

A "sector" (or more generally, a region) is an axis-aligned cube defined by a
center point given in galactic coordinates (l, b, distance from Sol) and a
side length in light years. The cube is aligned to the same equatorial
Cartesian frame used by the HYG catalog (+X toward the vernal equinox, +Z
toward the north celestial pole, +Y toward RA 6h/Dec 0), so catalog stars can
be filtered directly without re-projecting the whole catalog per query.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
from astropy.coordinates import SkyCoord
import astropy.units as u

import constants as c
import stellar
import constellations
import trek_classes
from planetary import estimate_zams_mass_from_luminosity as planetary_estimate_zams_mass


@dataclass
class Region:
    name: str
    shape: str  # currently only "cube" is supported
    size_ly: float
    center_l_deg: float
    center_b_deg: float
    center_distance_ly: float

    @property
    def center_pc(self) -> tuple[float, float, float]:
        return galactic_to_equatorial_cartesian_pc(
            self.center_l_deg, self.center_b_deg, self.center_distance_ly
        )

    @property
    def half_side_pc(self) -> float:
        return (self.size_ly / 2.0) * c.LY_TO_PC

    @property
    def volume_pc3(self) -> float:
        side_pc = self.size_ly * c.LY_TO_PC
        return side_pc ** 3


def galactic_to_equatorial_cartesian_pc(l_deg: float, b_deg: float, distance_ly: float) -> tuple[float, float, float]:
    coord = SkyCoord(l=l_deg * u.deg, b=b_deg * u.deg, distance=distance_ly * u.lyr, frame="galactic")
    cart = coord.icrs.cartesian
    return (cart.x.to(u.pc).value, cart.y.to(u.pc).value, cart.z.to(u.pc).value)


# ---------------------------------------------------------------------------
# Real (catalog) stars -> system dicts
# ---------------------------------------------------------------------------

def _stage_from_spect(spect: Optional[str]) -> str:
    if not spect:
        return "main_sequence"
    s = spect.strip()
    if s.startswith("D"):
        return "white_dwarf"
    if any(cls in s for cls in ("III", "II", "Ib", "Ia")):
        return "giant"
    return "main_sequence"


def _teff_from_color_index(ci: Optional[float]) -> Optional[float]:
    """Ballesteros (2012) empirical B-V -> Teff relation."""
    if ci is None or pd.isna(ci):
        return None
    bv = float(ci)
    return 4600.0 * (1.0 / (0.92 * bv + 1.7) + 1.0 / (0.92 * bv + 0.62))


def _resolve_real_star_name(row: pd.Series) -> str:
    """Priority chain for a real catalog star's display name: IAU proper
    name -> cleaned Bayer/Flamsteed designation -> Hipparcos number -> Henry
    Draper number -> internal HYG catalog id (for the ~1.5% of rows with
    none of the above). Verified to never fail across the full bundled
    catalog (109,400 rows, 0 crashes / 0 empty names)."""
    proper = row.get("proper")
    if isinstance(proper, str) and proper.strip():
        return proper.strip()

    bf = row.get("bf")
    if isinstance(bf, str) and bf.strip():
        cleaned = constellations.clean_bf_designation(bf)
        if cleaned:
            return cleaned

    hip = row.get("hip")
    if pd.notna(hip):
        return f"HIP {int(hip)}"

    hd = row.get("hd")
    if pd.notna(hd):
        return f"HD {int(hd)}"

    return f"HYG {int(row['id'])}"


def _hyg_row_to_star_dict(row: pd.Series, star_id: str, sector_center_pc) -> dict:
    spect = row.get("spect") if isinstance(row.get("spect"), str) else None
    stage = _stage_from_spect(spect)

    # Estimate physical properties from absolute magnitude / color index when
    # possible. This is a convenience derivation for display and planetary
    # zone purposes, not a precision astrophysical fit (real catalog stars
    # don't carry mass/radius/age directly).
    absmag = row.get("absmag")
    if pd.notna(absmag):
        luminosity_solar = 10 ** ((4.83 - absmag) / 2.5)
    else:
        luminosity_solar = 1.0

    teff = _teff_from_color_index(row.get("ci"))
    if teff is None:
        teff = 5772.0
    radius_solar = math.sqrt(max(luminosity_solar, 1e-6)) * (5772.0 / teff) ** 2
    zams_mass_solar = planetary_estimate_zams_mass(luminosity_solar) if stage == "main_sequence" else \
        planetary_estimate_zams_mass(luminosity_solar)

    position_ly = (
        (row["x"] - sector_center_pc[0]) * c.PC_TO_LY,
        (row["y"] - sector_center_pc[1]) * c.PC_TO_LY,
        (row["z"] - sector_center_pc[2]) * c.PC_TO_LY,
    )

    comp = row.get("comp")
    multiplicity = "single" if (pd.isna(comp) or comp is None or int(comp) <= 1) else "multiple"

    return {
        "id": star_id,
        "name": _resolve_real_star_name(row),
        "source": "hyg",
        "hyg_catalog_id": int(row["id"]),
        "position_ly": {"x": position_ly[0], "y": position_ly[1], "z": position_ly[2]},
        "stage": stage,
        "spectral_type": spect or "?",
        "mass_solar": zams_mass_solar,
        "zams_mass_solar": zams_mass_solar,
        "radius_solar": radius_solar,
        "luminosity_solar": luminosity_solar,
        "temperature_k": teff,
        "age_gyr": None,  # not derivable from catalog data without isochrone fitting
        "metallicity_fe_h": None,
        "multiplicity": multiplicity,
        "companions": [],
        "distance_from_sol_ly": row["dist"] * c.PC_TO_LY,
    }


def load_real_stars(catalog_df: pd.DataFrame, region: Region) -> list[dict]:
    import catalog as catalog_mod

    subset = catalog_mod.stars_in_box(catalog_df, region.center_pc, region.half_side_pc)
    center_pc = region.center_pc
    stars = []
    for i, (_, row) in enumerate(subset.iterrows()):
        stars.append(_hyg_row_to_star_dict(row, f"s-hyg-{i:04d}", center_pc))
    return stars


# ---------------------------------------------------------------------------
# Procedural fill
# ---------------------------------------------------------------------------

def expected_system_count(region: Region) -> int:
    return round(c.LOCAL_SYSTEM_DENSITY_PER_PC3 * region.volume_pc3)


def _random_position_in_box(rng: np.random.Generator, half_side_ly: float) -> tuple[float, float, float]:
    return tuple(rng.uniform(-half_side_ly, half_side_ly, size=3))


def generate_procedural_systems(region: Region, count: int, rng: np.random.Generator,
                                 registry: constellations.DesignationRegistry,
                                 start_index: int = 0) -> list[dict]:
    half_side_ly = region.size_ly / 2.0
    center_pc = region.center_pc
    systems = []
    for i in range(count):
        star_id = f"s-{start_index + i:04d}"
        position_ly = _random_position_in_box(rng, half_side_ly)

        absolute_pc = (
            center_pc[0] + position_ly[0] * c.LY_TO_PC,
            center_pc[1] + position_ly[1] * c.LY_TO_PC,
            center_pc[2] + position_ly[2] * c.LY_TO_PC,
        )
        constellation_abbr = constellations.constellation_for_position(*absolute_pc)
        name, _ = registry.next_designation(constellation_abbr)

        primary = stellar.generate_star(rng)

        is_multiple = rng.random() < c.MULTIPLE_SYSTEM_FRACTION
        companions = []
        if is_multiple:
            n_companions = 1 if rng.random() < 0.85 else 2
            for _ in range(n_companions):
                comp = stellar.generate_star(rng)
                separation_au = float(10 ** rng.uniform(0, 4))  # ~1 to 10,000 AU, log-uniform
                eccentricity = float(math.sqrt(rng.random()))  # thermal-ish eccentricity distribution
                companions.append({
                    "stellar_properties": comp,
                    "separation_au": separation_au,
                    "eccentricity": eccentricity,
                })

        systems.append({
            "id": star_id,
            "name": name,
            "source": "procedural",
            "position_ly": {"x": position_ly[0], "y": position_ly[1], "z": position_ly[2]},
            "primary": primary,
            "companions": companions,
        })
    return systems


def build_sector(region: Region, catalog_df: pd.DataFrame, seed: int) -> dict:
    rng = np.random.default_rng(seed)

    real_stars = load_real_stars(catalog_df, region)

    # A separate, independent RNG stream for designation numbering, so that
    # naming (an additive, cosmetic concern) never perturbs the star
    # population/property sampling stream — the same seed should keep
    # producing the same stars/positions/planets regardless of naming logic.
    naming_rng = np.random.default_rng([seed, 1])
    registry = constellations.DesignationRegistry(rng=naming_rng)
    registry.seed_used_numbers(real_stars)

    target_count = expected_system_count(region)
    procedural_count = max(0, target_count - len(real_stars))
    procedural_systems = generate_procedural_systems(
        region, procedural_count, rng, registry, start_index=len(real_stars)
    )

    return {
        "region": region,
        "real_stars": real_stars,
        "procedural_systems": procedural_systems,
        "expected_system_count": target_count,
    }


def _stellar_properties_to_dict(sp: "stellar.StellarProperties") -> dict:
    return {
        "stage": sp.stage,
        "spectral_type": sp.spectral_type,
        "mass_solar": sp.mass_solar,
        "zams_mass_solar": sp.zams_mass_solar,
        "radius_solar": sp.radius_solar,
        "luminosity_solar": sp.luminosity_solar,
        "temperature_k": sp.teff_k,
        "age_gyr": sp.age_gyr,
        "metallicity_fe_h": sp.metallicity_fe_h,
    }


def finalize_sector(built: dict, rng: np.random.Generator) -> list[dict]:
    """Attach planetary systems to every top-level star system (real +
    procedural) and normalize procedural systems into the same dict shape
    used for real catalog stars."""
    import planetary

    finalized = []

    for star in built["real_stars"]:
        metallicity = star["metallicity_fe_h"] if star["metallicity_fe_h"] is not None else 0.0
        age = star["age_gyr"] if star["age_gyr"] is not None else trek_classes.DEFAULT_REAL_STAR_AGE_GYR
        star["planetary_system"] = planetary.generate_planetary_system(
            rng, star["zams_mass_solar"], star["stage"], metallicity, age
        )
        finalized.append(star)

    for sysdata in built["procedural_systems"]:
        primary: stellar.StellarProperties = sysdata["primary"]
        primary_dict = _stellar_properties_to_dict(primary)

        companions = []
        for comp in sysdata["companions"]:
            comp_sp: stellar.StellarProperties = comp["stellar_properties"]
            comp_dict = _stellar_properties_to_dict(comp_sp)
            comp_dict["separation_au"] = comp["separation_au"]
            comp_dict["eccentricity"] = comp["eccentricity"]
            companions.append(comp_dict)

        planetary_system = planetary.generate_planetary_system(
            rng, primary.zams_mass_solar, primary.stage, primary.metallicity_fe_h, primary.age_gyr
        )

        finalized.append({
            "id": sysdata["id"],
            "name": sysdata["name"],
            "source": "procedural",
            "hyg_catalog_id": None,
            "position_ly": sysdata["position_ly"],
            **primary_dict,
            "multiplicity": "single" if not companions else ("binary" if len(companions) == 1 else "multiple"),
            "companions": companions,
            "planetary_system": planetary_system,
        })

    return finalized
