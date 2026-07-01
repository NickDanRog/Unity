"""Procedural stellar property generation.

Samples a zero-age-main-sequence (ZAMS) mass from the Kroupa (2001) IMF, then
derives physical properties (luminosity, radius, temperature, spectral type)
from standard main-sequence mass relations, and finally applies a simplified
evolutionary model (main sequence -> giant -> white dwarf, or -> neutron
star / black hole for massive stars) based on a sampled stellar age.

The mass-luminosity-radius relations and evolutionary lifetimes used here are
standard order-of-magnitude textbook approximations, not full isochrone
models. They are chosen for internal consistency and plausibility.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

import constants as c


# ---------------------------------------------------------------------------
# Kroupa IMF sampling
# ---------------------------------------------------------------------------

def _imf_unnormalized_cdf_breakpoints(m_min: float, m_max: float):
    """Build the piecewise power-law segments (with continuity) for the Kroupa IMF
    between m_min and m_max, returning segment bounds, exponents, and continuity
    scale factors so segments join smoothly at 0.08 and 0.5 Msun."""
    b1, b2 = c.KROUPA_BREAKS
    a0, a1, a2 = c.KROUPA_ALPHAS

    bounds = [m_min]
    for b in (b1, b2):
        if m_min < b < m_max:
            bounds.append(b)
    bounds.append(m_max)
    bounds = sorted(set(bounds))

    # scale factors k_i so that k_i * m^-alpha_i is continuous across breakpoints
    scales = [1.0]
    alphas = []
    for lo, hi in zip(bounds[:-1], bounds[1:]):
        mid = (lo + hi) / 2.0
        if mid < b1:
            alphas.append(a0)
        elif mid < b2:
            alphas.append(a1)
        else:
            alphas.append(a2)
    for i in range(1, len(alphas)):
        prev_alpha, this_alpha = alphas[i - 1], alphas[i]
        joint = bounds[i]
        prev_scale = scales[i - 1]
        # continuity: prev_scale * joint^-prev_alpha == new_scale * joint^-this_alpha
        new_scale = prev_scale * joint ** (this_alpha - prev_alpha)
        scales.append(new_scale)
    return bounds, alphas, scales


def sample_zams_mass(rng: np.random.Generator, m_min: float = None, m_max: float = None) -> float:
    """Draw a single ZAMS stellar mass (in solar masses) from the Kroupa IMF
    via inverse-transform sampling over piecewise power-law segments."""
    m_min = m_min if m_min is not None else c.KROUPA_MASS_MIN
    m_max = m_max if m_max is not None else c.KROUPA_MASS_MAX

    bounds, alphas, scales = _imf_unnormalized_cdf_breakpoints(m_min, m_max)

    # integral of k*m^-alpha dm over each segment (mass-weighted by number, not mass)
    def seg_integral(lo, hi, alpha, k):
        if abs(alpha - 1.0) < 1e-9:
            return k * (math.log(hi) - math.log(lo))
        p = 1.0 - alpha
        return k * (hi ** p - lo ** p) / p

    seg_weights = [
        seg_integral(lo, hi, a, k)
        for lo, hi, a, k in zip(bounds[:-1], bounds[1:], alphas, scales)
    ]
    total = sum(seg_weights)
    u = rng.random() * total

    cum = 0.0
    for i, w in enumerate(seg_weights):
        if u <= cum + w or i == len(seg_weights) - 1:
            lo, hi, alpha, k = bounds[i], bounds[i + 1], alphas[i], scales[i]
            local_u = (u - cum) / w if w > 0 else 0.0
            if abs(alpha - 1.0) < 1e-9:
                log_lo = math.log(lo)
                log_hi = math.log(hi)
                return math.exp(log_lo + local_u * (log_hi - log_lo))
            p = 1.0 - alpha
            lo_p, hi_p = lo ** p, hi ** p
            val = (lo_p + local_u * (hi_p - lo_p)) ** (1.0 / p)
            return val
        cum += w
    return bounds[-1]


# ---------------------------------------------------------------------------
# Main-sequence physical relations
# ---------------------------------------------------------------------------

def ms_luminosity_solar(mass_solar: float) -> float:
    """Piecewise mass-luminosity relation for main-sequence stars (solar units)."""
    m = mass_solar
    if m < 0.43:
        return 0.23 * m ** 2.3
    if m < 2.0:
        return m ** 4.0
    if m < 20.0:
        return 1.4 * m ** 3.5
    return 32000.0 * m


def ms_radius_solar(mass_solar: float) -> float:
    """Approximate mass-radius relation for main-sequence stars (solar units)."""
    m = mass_solar
    if m < 1.0:
        return m ** 0.8
    return m ** 0.57


def ms_lifetime_gyr(mass_solar: float) -> float:
    m = max(mass_solar, 1e-3)
    return c.SUN_MS_LIFETIME_GYR * m ** -2.5


def teff_from_lr(luminosity_solar: float, radius_solar: float) -> float:
    """Stefan-Boltzmann: L = 4 pi R^2 sigma T^4 -> T relative to solar Teff (5772 K)."""
    sun_teff = 5772.0
    return sun_teff * (luminosity_solar ** 0.25) / (radius_solar ** 0.5)


_SPECTRAL_BOUNDARIES = [
    (30000.0, "O"),
    (10000.0, "B"),
    (7500.0, "A"),
    (6000.0, "F"),
    (5200.0, "G"),
    (3700.0, "K"),
    (0.0, "M"),
]


def spectral_class_from_teff(teff_k: float) -> str:
    for lower, letter in _SPECTRAL_BOUNDARIES:
        if teff_k >= lower:
            return letter
    return "M"


def spectral_type_string(teff_k: float, luminosity_class: str = "V") -> str:
    """e.g. 'G2V' — letter class from Teff, subtype 0-9 interpolated within the
    class's temperature range, plus a luminosity class suffix."""
    bounds = _SPECTRAL_BOUNDARIES
    for i, (lower, letter) in enumerate(bounds):
        if teff_k >= lower:
            upper = bounds[i - 1][0] if i > 0 else lower * 1.5
            if upper <= lower:
                subtype = 5
            else:
                frac = 1.0 - (teff_k - lower) / (upper - lower)
                subtype = int(round(max(0.0, min(9.0, frac * 9))))
            return f"{letter}{subtype}{luminosity_class}"
    return f"M9{luminosity_class}"


# ---------------------------------------------------------------------------
# Evolutionary stage
# ---------------------------------------------------------------------------

@dataclass
class StellarProperties:
    zams_mass_solar: float
    age_gyr: float
    stage: str  # main_sequence | giant | white_dwarf | neutron_star | black_hole
    mass_solar: float
    radius_solar: float
    luminosity_solar: float
    teff_k: float
    spectral_type: str
    metallicity_fe_h: float


def sample_age_gyr(rng: np.random.Generator, ms_lifetime_gyr_: float) -> float:
    """Sample a stellar age. Uses a flat star-formation-history approximation
    over the galactic disk's ~10 Gyr age, capped so a star is never (much)
    older than the disk itself. Massive, short-lived stars self-select young
    because we still cap total lifetime considered below at disk age."""
    disk_age_gyr = 10.0
    max_age = min(disk_age_gyr, ms_lifetime_gyr_ + c.GIANT_PHASE_FRACTION * ms_lifetime_gyr_ * 3 + 5.0)
    return rng.random() * max_age


def generate_star(rng: np.random.Generator) -> StellarProperties:
    zams_mass = sample_zams_mass(rng)
    tau_ms = ms_lifetime_gyr(zams_mass)
    age = sample_age_gyr(rng, tau_ms)
    metallicity = float(rng.normal(c.METALLICITY_MEAN, c.METALLICITY_STDDEV))

    if age < tau_ms:
        stage = "main_sequence"
        mass = zams_mass
        radius = ms_radius_solar(mass)
        lum = ms_luminosity_solar(mass)
        teff = teff_from_lr(lum, radius)
    elif zams_mass < c.WD_PROGENITOR_MAX_MASS:
        giant_duration = c.GIANT_PHASE_FRACTION * tau_ms
        if age < tau_ms + giant_duration:
            stage = "giant"
            mass = zams_mass
            progress = (age - tau_ms) / giant_duration if giant_duration > 0 else 1.0
            radius = (10.0 + 90.0 * progress) * (mass ** 0.3)
            lum = 100.0 * (mass ** 1.5) * (1.0 + 5.0 * progress)
            teff = teff_from_lr(lum, radius)
        else:
            stage = "white_dwarf"
            mass = c.WD_IFMR_SLOPE * zams_mass + c.WD_IFMR_INTERCEPT
            radius = 0.01 * mass ** (-1.0 / 3.0)
            cooling_age_gyr = max(age - tau_ms - giant_duration, 0.01)
            teff = 25000.0 * cooling_age_gyr ** -0.4
            lum = 4.0 * math.pi * (radius * c.SOLAR_RADIUS_KM * 1000) ** 2 * 5.670374e-8 * teff ** 4
            lum /= 3.828e26  # to solar luminosities
    elif zams_mass < c.NS_PROGENITOR_MAX_MASS:
        stage = "neutron_star"
        mass = c.NEUTRON_STAR_MASS_SOLAR
        radius = c.NEUTRON_STAR_RADIUS_KM / c.SOLAR_RADIUS_KM
        teff = float(rng.uniform(5e5, 1e6))
        lum = 4.0 * math.pi * (radius * c.SOLAR_RADIUS_KM * 1000) ** 2 * 5.670374e-8 * teff ** 4 / 3.828e26
    else:
        stage = "black_hole"
        mass = c.BLACK_HOLE_FALLBACK_FRACTION * zams_mass
        schwarzschild_km = 2 * c.G_KM3_KG_S2 * (mass * c.SOLAR_MASS_KG) / (299792.458 ** 2)
        radius = schwarzschild_km / c.SOLAR_RADIUS_KM
        teff = 0.0
        lum = 0.0

    if stage in ("main_sequence", "giant"):
        spectral_class = "V" if stage == "main_sequence" else "III"
        spect = spectral_type_string(teff, spectral_class)
    elif stage == "white_dwarf":
        spect = f"D{spectral_class_from_teff(teff)}"
    elif stage == "neutron_star":
        spect = "NS"
    else:
        spect = "BH"

    return StellarProperties(
        zams_mass_solar=zams_mass,
        age_gyr=age,
        stage=stage,
        mass_solar=mass,
        radius_solar=radius,
        luminosity_solar=lum,
        teff_k=teff,
        spectral_type=spect,
        metallicity_fe_h=metallicity,
    )
