"""Planetary system generation.

Approach:
 1. Define formation zones (hot/warm/cool rocky, giant, outer) scaled from the
    star's *main-sequence* luminosity (the luminosity it had for most of its
    life, when its protoplanetary disk existed) using standard scalings for
    the snow line (Kennedy & Kenyon 2008-style) and habitable zone
    (simplified Kopparapu-style sqrt(L) scaling).
 2. Draw a candidate planet count per zone from a Poisson process whose rate
    is loosely informed by Kepler-era occurrence-rate literature (more
    close-in small planets around low-mass stars; giant-planet occurrence
    rising with stellar mass and metallicity). These are illustrative rates
    tuned for plausibility, not a fit to any single published table.
 3. Assign type/mass/radius per candidate from established mass-radius
    regimes (terrestrial, sub-Neptune, ice giant, gas giant, dwarf planet).
 4. Hand the whole candidate set to `rebound` for an N-body integration with
    inflated (Hill-radius-based) collision radii, so that any dynamically
    unstable pairs merge into a single stable body rather than being left in
    a physically implausible crossing-orbit configuration. The
    post-integration osculating elements become the final orbit.
 5. Evolved stars (giants/white dwarfs) have inner planets removed to
    represent engulfment during the giant-branch phase. Neutron stars and
    black holes are assumed to have had their planetary systems destroyed or
    ejected by the supernova and are not given planets.
 6. Gas/ice giants get a Poisson-sampled moon system; asteroid/debris belts
    are represented as zone markers near the snow line and in the outer
    system rather than as individually simulated bodies.

Planets are only generated around each system's primary star (not around
binary companions) — a deliberate v1 scope cut, noted in PROJECT.md.
"""
from __future__ import annotations

import math
from typing import Optional

import numpy as np
import rebound

import constants as c
import trek_classes
import nomenclature

EARTH_MASS_IN_SOLAR = c.EARTH_MASS_KG / c.SOLAR_MASS_KG
JUPITER_MASS_EARTH = 317.8


def zone_bounds(luminosity_solar: float, mass_solar: float) -> dict:
    sqrt_l = math.sqrt(max(luminosity_solar, 1e-6))
    snow_line_au = 2.7 * sqrt_l
    return {
        "hot": (0.05 * sqrt_l, 0.5 * sqrt_l),
        "warm_habitable": (0.5 * sqrt_l, 1.67 * sqrt_l),
        "cool": (1.67 * sqrt_l, snow_line_au),
        "giant": (snow_line_au, 5.0 * snow_line_au),
        "outer": (5.0 * snow_line_au, 30.0 * sqrt_l + 5.0 * snow_line_au),
        "snow_line_au": snow_line_au,
        "habitable_zone_au": {"inner": 0.95 * sqrt_l, "outer": 1.67 * sqrt_l},
    }


def _lowmass_boost(mass_solar: float) -> float:
    return float(np.clip(1.0 / max(mass_solar, 0.08), 0.5, 2.5))


def zone_lambda(zone: str, mass_solar: float, metallicity_fe_h: float) -> float:
    lowmass = _lowmass_boost(mass_solar)
    if zone == "hot":
        return 0.15 * lowmass
    if zone == "warm_habitable":
        return 0.35 * lowmass
    if zone == "cool":
        return 0.25 * lowmass
    if zone == "giant":
        metallicity_boost = 10 ** (0.8 * metallicity_fe_h)
        mass_boost = float(np.clip(mass_solar, 0.3, 3.0))
        return float(np.clip(0.12 * metallicity_boost * mass_boost, 0.0, 0.6))
    if zone == "outer":
        return 0.18
    raise ValueError(zone)


_INNER_ZONE_TYPE_WEIGHTS = {
    "hot": {"terrestrial": 0.8, "sub_neptune": 0.2},
    "warm_habitable": {"terrestrial": 0.6, "sub_neptune": 0.4},
    "cool": {"terrestrial": 0.4, "sub_neptune": 0.6},
}
_OUTER_ZONE_TYPE_WEIGHTS = {
    "giant": {"gas_giant": 0.7, "ice_giant": 0.3},
    "outer": {"ice_giant": 0.5, "dwarf_planet": 0.5},
}


def _weighted_choice(rng: np.random.Generator, weights: dict) -> str:
    keys = list(weights.keys())
    probs = np.array([weights[k] for k in keys])
    probs = probs / probs.sum()
    return keys[rng.choice(len(keys), p=probs)]


def _mass_radius_for_type(rng: np.random.Generator, body_type: str) -> tuple[float, float]:
    if body_type == "terrestrial":
        mass_earth = 10 ** rng.uniform(math.log10(0.1), math.log10(3.0))
        radius_earth = mass_earth ** 0.27
    elif body_type == "sub_neptune":
        mass_earth = 10 ** rng.uniform(math.log10(2.0), math.log10(10.0))
        radius_earth = mass_earth ** 0.59
    elif body_type == "gas_giant":
        mass_earth = 10 ** rng.uniform(math.log10(20.0), math.log10(600.0))
        radius_earth = 11.2 * (mass_earth / JUPITER_MASS_EARTH) ** 0.02
    elif body_type == "ice_giant":
        mass_earth = 10 ** rng.uniform(math.log10(10.0), math.log10(30.0))
        radius_earth = 3.8 * (mass_earth / 17.0) ** 0.3
    elif body_type == "dwarf_planet":
        mass_earth = 10 ** rng.uniform(math.log10(0.0001), math.log10(0.01))
        radius_earth = mass_earth ** 0.3
    else:
        raise ValueError(body_type)
    return mass_earth, radius_earth


def generate_candidate_planets(rng: np.random.Generator, luminosity_solar: float, mass_solar: float,
                                metallicity_fe_h: float) -> list[dict]:
    zones = zone_bounds(luminosity_solar, mass_solar)
    candidates = []
    for zone_name in ("hot", "warm_habitable", "cool", "giant", "outer"):
        lo, hi = zones[zone_name]
        if lo <= 0 or hi <= lo:
            continue
        lam = zone_lambda(zone_name, mass_solar, metallicity_fe_h)
        n = rng.poisson(lam)
        weights = _INNER_ZONE_TYPE_WEIGHTS.get(zone_name) or _OUTER_ZONE_TYPE_WEIGHTS.get(zone_name)
        for _ in range(n):
            a_au = 10 ** rng.uniform(math.log10(lo), math.log10(hi))
            e = float(np.clip(rng.rayleigh(0.05), 0.0, 0.6))
            inc_deg = float(np.clip(rng.rayleigh(1.5), 0.0, 25.0))
            body_type = _weighted_choice(rng, weights)
            mass_earth, radius_earth = _mass_radius_for_type(rng, body_type)
            candidates.append({
                "type": body_type,
                "a_au": a_au,
                "e": e,
                "inc_deg": inc_deg,
                "mass_earth": mass_earth,
                "radius_earth": radius_earth,
            })
    return candidates


def _hill_radius_au(a_au: float, mass_earth: float, star_mass_solar: float) -> float:
    mass_solar_ratio = (mass_earth * EARTH_MASS_IN_SOLAR) / (3.0 * star_mass_solar)
    return a_au * mass_solar_ratio ** (1.0 / 3.0)


def relax_with_nbody(rng: np.random.Generator, star_mass_solar: float, candidates: list[dict]) -> list[dict]:
    """Integrate candidate planets with rebound, merging any that undergo
    close/unstable encounters, and return the final list with osculating
    orbital elements."""
    if len(candidates) == 0:
        return []
    if len(candidates) == 1:
        p = candidates[0]
        period_years = math.sqrt(p["a_au"] ** 3 / star_mass_solar)
        return [{**p, "period_days": period_years * 365.25}]

    sim = rebound.Simulation()
    sim.units = ("yr", "AU", "Msun")
    sim.add(m=star_mass_solar)

    meta = []
    for cand in candidates:
        mass_solar = cand["mass_earth"] * EARTH_MASS_IN_SOLAR
        hill_r = _hill_radius_au(cand["a_au"], cand["mass_earth"], star_mass_solar)
        f = float(rng.uniform(0, 2 * math.pi))
        sim.add(
            m=mass_solar,
            a=cand["a_au"],
            e=cand["e"],
            inc=math.radians(cand["inc_deg"]),
            Omega=float(rng.uniform(0, 2 * math.pi)),
            omega=float(rng.uniform(0, 2 * math.pi)),
            f=f,
            r=hill_r,
        )
        meta.append(dict(cand))

    sim.move_to_com()
    sim.collision = "direct"
    sim.collision_resolve = "merge"
    sim.integrator = "whfast"
    innermost_period = min(math.sqrt(c["a_au"] ** 3 / star_mass_solar) for c in candidates)
    sim.dt = innermost_period / 25.0

    # Track particle identities through mergers via a parallel metadata list
    # indexed to sim.particles[1:] order; rebound compacts the array on merge,
    # so we resync by mass/position matching after integration instead of
    # relying on stable indices mid-integration.
    total_mass_before = sum(cd["mass_earth"] for cd in candidates)

    integration_years = max(2000.0, 500.0 * innermost_period)
    try:
        sim.integrate(integration_years)
    except rebound.Collision:
        pass

    results = []
    for p in sim.particles[1:]:
        orbit = p.orbit(primary=sim.particles[0])
        mass_earth = p.m / EARTH_MASS_IN_SOLAR
        period_days = orbit.P * 365.25
        # Reconstruct a representative radius/type from merged mass using the
        # dominant (most massive contributor's) type as a heuristic.
        best_match = min(meta, key=lambda cd: abs(cd["mass_earth"] - mass_earth))
        results.append({
            "type": best_match["type"],
            "a_au": orbit.a,
            "e": max(0.0, orbit.e),
            "inc_deg": math.degrees(orbit.inc),
            "mass_earth": mass_earth,
            "radius_earth": best_match["radius_earth"] * (mass_earth / max(best_match["mass_earth"], 1e-9)) ** 0.3,
            "period_days": period_days,
        })
    return results


def generate_moons(rng: np.random.Generator, planet_type: str, planet_mass_earth: float, planet_a_au: float,
                    star_mass_solar: float) -> list[dict]:
    if planet_type in ("gas_giant", "ice_giant"):
        lam = float(np.clip(2.0 + 3.0 * math.log10(max(planet_mass_earth, 1.0) / 10.0), 0.0, 8.0))
    elif planet_type == "terrestrial":
        lam = 0.15
    else:
        lam = 0.0
    n_moons = rng.poisson(lam) if lam > 0 else 0
    if n_moons == 0:
        return []

    hill_r_au = _hill_radius_au(planet_a_au, planet_mass_earth, star_mass_solar)
    moons = []
    for _ in range(n_moons):
        mass_fraction = 10 ** rng.uniform(-5, -2)
        moon_mass_earth = planet_mass_earth * mass_fraction
        moon_radius_earth = max(moon_mass_earth, 1e-6) ** 0.27
        orbit_radius_au = hill_r_au * (10 ** rng.uniform(-2, -0.4))
        period_days = 2 * math.pi * math.sqrt(
            (orbit_radius_au * c.AU_KM) ** 3 / (c.G_KM3_KG_S2 * planet_mass_earth * c.EARTH_MASS_KG)
        ) / 86400.0
        moons.append({
            "mass_earth": moon_mass_earth,
            "radius_earth": moon_radius_earth,
            "orbit_radius_au": orbit_radius_au,
            "period_days": period_days,
        })

    # Ordered innermost-first so ids/names (assigned by the caller) read as
    # "closest moon first", matching the user-facing alphabetical naming
    # scheme (see nomenclature.letter_designation).
    moons.sort(key=lambda m: m["orbit_radius_au"])
    for i, m in enumerate(moons):
        m["id"] = f"m{i}"
    return moons


def engulfment_radius_au(zams_mass_solar: float) -> float:
    """Rough giant-branch maximum radius, in AU, used to remove planets that
    would have been engulfed as the star left the main sequence."""
    return 1.0 * (zams_mass_solar ** 0.3)


def generate_planetary_system(rng: np.random.Generator, zams_mass_solar: float, current_stage: str,
                               metallicity_fe_h: float, age_gyr: float) -> dict:
    ms_luminosity = _ms_luminosity_for_zams(zams_mass_solar)
    zones = zone_bounds(ms_luminosity, zams_mass_solar)

    if current_stage in ("neutron_star", "black_hole"):
        return {"habitable_zone_au": zones["habitable_zone_au"], "bodies": [], "belts": []}

    candidates = generate_candidate_planets(rng, ms_luminosity, zams_mass_solar, metallicity_fe_h)

    if current_stage in ("giant", "white_dwarf"):
        cutoff = engulfment_radius_au(zams_mass_solar)
        candidates = [c_ for c_ in candidates if c_["a_au"] > cutoff]

    planets = relax_with_nbody(rng, max(zams_mass_solar, 0.08), candidates)
    planets.sort(key=lambda p: p["a_au"])

    hz_inner_au = zones["habitable_zone_au"]["inner"]
    hz_outer_au = zones["habitable_zone_au"]["outer"]
    snow_line_au = zones["snow_line_au"]

    for i, p in enumerate(planets):
        p["id"] = f"p{i}"
        p["name"] = nomenclature.roman_numeral(i + 1)
        p["moons"] = generate_moons(rng, p["type"], p["mass_earth"], p["a_au"], max(zams_mass_solar, 0.08))
        for j, m in enumerate(p["moons"]):
            m["name"] = f"{p['name']}-{nomenclature.letter_designation(j)}"
        p["planetary_class"] = trek_classes.classify_planet(
            p, age_gyr=age_gyr, snow_line_au=snow_line_au,
            hz_inner_au=hz_inner_au, hz_outer_au=hz_outer_au,
        )
        for m in p["moons"]:
            m["planetary_class"] = trek_classes.classify_moon(
                m, parent_planet_a_au=p["a_au"], age_gyr=age_gyr,
                snow_line_au=snow_line_au, hz_inner_au=hz_inner_au, hz_outer_au=hz_outer_au,
            )

    belts = []
    if current_stage == "main_sequence":
        if rng.random() < 0.4:
            sl = zones["snow_line_au"]
            belts.append({"id": "belt-main", "type": "asteroid_belt", "inner_au": 0.9 * sl, "outer_au": 1.1 * sl})
        if rng.random() < 0.5:
            outer_lo, outer_hi = zones["outer"]
            belts.append({"id": "belt-outer", "type": "kuiper_belt", "inner_au": outer_hi * 0.8, "outer_au": outer_hi * 1.3})

    return {
        "habitable_zone_au": zones["habitable_zone_au"],
        "bodies": planets,
        "belts": belts,
    }


def _ms_luminosity_for_zams(mass_solar: float) -> float:
    import stellar
    return stellar.ms_luminosity_solar(mass_solar)


def estimate_zams_mass_from_luminosity(luminosity_solar: float) -> float:
    """Invert the piecewise mass-luminosity relation numerically (bisection)
    to approximate a ZAMS mass for catalog stars, which don't carry a mass
    field directly."""
    import stellar
    lo, hi = 0.08, 50.0
    target = max(luminosity_solar, 1e-6)
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if stellar.ms_luminosity_solar(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0
