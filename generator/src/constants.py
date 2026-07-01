"""Physical/astronomical constants and simplified model parameters.

All the approximations here are standard textbook-level relations
(e.g. Carroll & Ostlie, "An Introduction to Modern Astrophysics") chosen for
plausibility and internal consistency rather than research-grade precision.
This is a game data generator, not a stellar-evolution research tool.
"""

PC_TO_LY = 3.2615637771674  # 1 parsec in light years
LY_TO_PC = 1.0 / PC_TO_LY

SOLAR_MASS_KG = 1.98892e30
SOLAR_RADIUS_KM = 696_340.0
EARTH_MASS_KG = 5.9722e24
EARTH_RADIUS_KM = 6371.0
AU_KM = 149_597_870.7
G_KM3_KG_S2 = 6.6743e-20  # gravitational constant in km^3 kg^-1 s^-2

# --- Kroupa (2001) initial mass function ---
# dN/dM ~ M^-alpha, piecewise, in solar masses.
KROUPA_BREAKS = (0.08, 0.5)
KROUPA_ALPHAS = (0.3, 1.3, 2.3)  # exponents for [min,0.08), [0.08,0.5), [0.5,max)
KROUPA_MASS_MIN = 0.08  # hydrogen-burning limit; below this is a brown dwarf, not modeled
KROUPA_MASS_MAX = 50.0  # practical upper cutoff for sampling (higher masses vanishingly rare)

# --- Stellar population / density ---
# Derived from the RECONS 10-parsec census (~373 known star systems within 10 pc
# of Sol as of the mid-2020s): 373 / ((4/3)*pi*10^3) systems per pc^3.
LOCAL_SYSTEM_DENSITY_PER_PC3 = 373.0 / ((4.0 / 3.0) * 3.14159265358979 * 10.0 ** 3)

# Fraction of stellar systems that are multiple (binary+) rather than single.
MULTIPLE_SYSTEM_FRACTION = 0.45

# --- Stellar evolution (simplified) ---
SUN_MS_LIFETIME_GYR = 10.0
GIANT_PHASE_FRACTION = 0.10  # post-MS giant/AGB phase as a fraction of MS lifetime
WD_PROGENITOR_MAX_MASS = 8.0  # Msun; below this, star ends as a white dwarf
NS_PROGENITOR_MAX_MASS = 20.0  # Msun; between WD_PROGENITOR_MAX and this -> neutron star
# above NS_PROGENITOR_MAX_MASS -> black hole

# Kalirai et al. (2008) initial-final mass relation for white dwarfs.
WD_IFMR_SLOPE = 0.109
WD_IFMR_INTERCEPT = 0.394

NEUTRON_STAR_MASS_SOLAR = 1.4
NEUTRON_STAR_RADIUS_KM = 12.0
BLACK_HOLE_FALLBACK_FRACTION = 0.24  # crude remnant-mass fraction of progenitor ZAMS mass

# --- Metallicity ---
# Approximate solar-neighborhood [Fe/H] distribution: roughly Gaussian.
METALLICITY_MEAN = 0.0
METALLICITY_STDDEV = 0.2
