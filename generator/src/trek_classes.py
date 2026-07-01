"""Star Trek-style planetary classification (Class A-Q terrestrial, I/J gaseous).

This is a fictional, non-scientific classification layer derived from
already-generated physical properties (zone relative to the frost line and
habitable zone, mass tier, star age, orbital eccentricity). It does not
change or feed back into any existing physical generation logic (`type`,
`a_au`, `e`, `mass_earth`, `radius_earth`, moon generation, N-body
relaxation) — it's a pure, deterministic derived/display layer.

CLASS_DATA is transcribed verbatim from the user-authored reference
`.claude/planet_classes.md` (that file lives in a gitignored directory and
is not committed as-is — this module is its canonical tracked home).

See PROJECT.md's "Planetary classification scheme" section for the full
decision tree, rationale for the two documented fixes (Class H's carve-out,
Class E's age-based split), and the list of judgment-call constants below.
"""
from __future__ import annotations

from typing import Optional

# Mass-tier thresholds, moon size cutoff, eccentricity/age gates. The source
# doc gives no numeric size bounds for any class -- these are implementation
# judgment calls, chosen to keep every class reachable and roughly plausible
# relative to the existing mass/radius ranges in planetary.py. Tunable.
SMALL_MASS_EARTH = 0.5
LARGE_MASS_EARTH = 1.8
MOON_CLASS_D_RADIUS_EARTH = 0.15
ECCENTRICITY_Q_THRESHOLD = 0.3
YOUNG_AGE_GYR_THRESHOLD = 1.0
VERY_YOUNG_AGE_GYR_THRESHOLD = 0.1
DEFAULT_REAL_STAR_AGE_GYR = 5.0

CLASS_DATA: dict[str, dict] = {
    "A": {
        "title": "Geothermal",
        "description": "Tiny and young worlds with surfaces that are usually molten with the possibility of volcanic activity. If there is any atmosphere it would be very thin.",
        "lifeforms": "Extremophiles only",
    },
    "B": {
        "title": "Geomorteus",
        "description": "Young, mid-sized terrestrial planets which often have partially molten surfaces and active volcanoes. Any atmosphere would likely be very thin.",
        "lifeforms": "Extremophiles only",
    },
    "C": {
        "title": "Geoinactive",
        "description": "Young, geologically inactive planets. Often covered in ice and/or frozen gasses.",
        "lifeforms": "Extremophiles only",
    },
    "D": {
        "title": "Dwarf Planet (Spherical) or Planetoid (Non-spherical)",
        "description": "Smaller planetoids and dwarf planets that are geologically inactive. Class D planetary bodies are most often found as moons and/or asteroids.",
        "lifeforms": "Extremophiles only",
    },
    "E": {
        "title": "Geoplastic",
        "description": "Small, young, and highly volcanically active planets in the process of forming. This is a transitional classification as class E planets eventually transform into another planetary type. Their surfaces are largely molten.",
        "lifeforms": "Extremophiles only",
    },
    "F": {
        "title": "Geometallic",
        "description": "Worlds with volcanically active surfaces, heavy metallic cores, and significant concentrations of heavier elements.",
        "lifeforms": "Flora or Fauna with a metalloid-based biology",
    },
    "G": {
        "title": "Geocrystalline",
        "description": "Larger terrestrial worlds whose surfaces that are still solidifying and are dominated by mineral and/or metallic crystalline structures. Their atmospheres contain carbon dioxide and other toxic gases.",
        "lifeforms": "single-celled organisms",
    },
    "H": {
        "title": "Barren",
        "description": "These are desert worlds with barren surfaces that are either hot and arid if in closer orbit of the parent star, or covered with icy tundra if in a more distant orbit. These planets have very thin atmospheres, usually of argon, nitrogen, or oxygen.",
        "lifeforms": "Extremophiles only",
    },
    "K": {
        "title": "Adaptable",
        "description": "Fully formed planets with barren surfaces and little if any surface water. Their atmospheres are thin, and comprise mostly carbon dioxide. Class K planets that exist within a star's habitable zone can often be terraformed to support humanoid lifeforms.",
        "lifeforms": "single celled organisms",
    },
    "L": {
        "title": "Limited",
        "description": "Geologically active worlds with barren surfaces that contain little water. Their atmospheres are mainly oxygen and argon with high concentrations of carbon dioxide. Class L worlds are often compatible with terraforming practices.",
        "lifeforms": "simple plant life",
    },
    "M": {
        "title": "Terrestrial",
        "description": "Geologically active worlds with rocky surfaces and abundant surface water. Their atmospheres most often contain oxygen and nitrogen with other trace gases. Most humanoid lifeforms developed on class M worlds. Class M worlds are considered the most easy to terraform.",
        "lifeforms": "any",
    },
    "N": {
        "title": "Reducing",
        "description": "Barren and rocky terrestrial worlds with extremely high surface temperatures caused by an intense greenhouse effect. Their atmospheres are extremely dense, consisting mainly of carbon dioxide and corrosive sulfides, with water vapor occasionally present. Lifeforms found here are limited to the upper layers of atmosphere.",
        "lifeforms": "single-celled organisms",
    },
    "O": {
        "title": "Pelagic",
        "description": "Terrestrial worlds whose surface consists of 95% or more surface water. Class O worlds are less geologically active than class M worlds, and show considerable variation in their atmospheric makeup. These worlds are often capable of being terraformed.",
        "lifeforms": "any",
    },
    "P": {
        "title": "Aquarian",
        "description": "Terrestrial worlds similar to Class O planets with an abundance of surface water, however almost all of it is locked in frozen ice. Liquid water may be present under the ice but at extreme depths.",
        "lifeforms": "simple plant and animal life",
    },
    "Q": {
        "title": "Variable",
        "description": "These planets have variable surface conditions because they either orbit a variable star whose power output fluctuates, or their distance from their primary star varies greatly due to a sufficiently eccentric orbit. The result is a world where temperatures fluctuate within extreme levels.",
        "lifeforms": "Extremophiles only",
    },
    "I": {
        "title": "Gas Supergiant",
        "description": "These are Gas Super-giants, over 140,000 km in diameter. They are most often composed almost entirely of hydrogen and helium, but may contain water vapor as well. They may contain a solid metallic mass core and radiate heat. They can have hundreds of moons and often also feature water ice rings.",
        "lifeforms": "Extremophiles only",
    },
    "J": {
        "title": "Gas Giant",
        "description": "These are Gas Giants less than 140,000 km in diameter. They are mainly comprised of gases and could have a solid rocky or metallic core. They can have many moons as well as water ice rings.",
        "lifeforms": "Extremophiles only",
    },
}


def _zone_of(a_au: float, snow_line_au: float, hz_inner_au: float, hz_outer_au: float) -> str:
    """Bucket an orbital distance relative to the habitable zone and frost
    line (snow line), reusing planetary.zone_bounds()'s existing output."""
    if a_au < hz_inner_au:
        return "hot"
    if a_au <= hz_outer_au:
        return "habitable"
    if a_au <= snow_line_au:
        return "cool"
    return "outer"


def _placement_note(code: str, a_au: float, snow_line_au: float, hz_inner_au: float) -> Optional[str]:
    if code == "J":
        if a_au < hz_inner_au:
            return "Hot Giant"
        if a_au > snow_line_au:
            return "Ice Giant"
        return None
    if code == "K" and a_au > snow_line_au:
        return "Transjovian"
    return None


def _class_result(code: str, placement_note: Optional[str]) -> dict:
    data = CLASS_DATA[code]
    return {
        "code": code,
        "title": data["title"],
        "description": data["description"],
        "lifeforms": data["lifeforms"],
        "placement_note": placement_note,
    }


def classify_body(*, body_type: str, a_au: float, e: float, mass_earth: float,
                   radius_earth: float, age_gyr: float, snow_line_au: float,
                   hz_inner_au: float, hz_outer_au: float, is_moon: bool = False) -> dict:
    """Deterministic decision tree mapping already-generated physical
    properties to a Trek-style class. See PROJECT.md's "Planetary
    classification scheme" section for the full rationale."""

    if body_type == "gas_giant":
        return _class_result("I", None)

    if body_type in ("ice_giant", "sub_neptune"):
        note = _placement_note("J", a_au, snow_line_au, hz_inner_au)
        return _class_result("J", note)

    if e > ECCENTRICITY_Q_THRESHOLD:
        return _class_result("Q", None)

    if body_type == "dwarf_planet":
        return _class_result("D", None)

    if is_moon and radius_earth < MOON_CLASS_D_RADIUS_EARTH:
        return _class_result("D", None)

    zone = _zone_of(a_au, snow_line_au, hz_inner_au, hz_outer_au)

    if age_gyr < YOUNG_AGE_GYR_THRESHOLD:
        if zone == "outer":
            return _class_result("C", None)
        if age_gyr < VERY_YOUNG_AGE_GYR_THRESHOLD:
            return _class_result("E", None)
        if mass_earth < SMALL_MASS_EARTH:
            return _class_result("A", None)
        return _class_result("B", None)

    # Mature branch
    if zone == "habitable":
        hz_frac = (a_au - hz_inner_au) / max(hz_outer_au - hz_inner_au, 1e-9)
        if hz_frac >= 0.75:
            return _class_result("L", None)
        if mass_earth >= LARGE_MASS_EARTH:
            return _class_result("O", None)
        return _class_result("M", None)

    if zone == "outer":
        if mass_earth < SMALL_MASS_EARTH:
            return _class_result("P", None)
        note = _placement_note("K", a_au, snow_line_au, hz_inner_au)
        return _class_result("K", note)

    # zone in ("hot", "cool"): within the frost line, outside the habitable zone
    if mass_earth >= LARGE_MASS_EARTH:
        return _class_result("G", None)
    if mass_earth < SMALL_MASS_EARTH:
        return _class_result("H", None)
    if zone == "hot":
        return _class_result("N", None)
    return _class_result("F", None)


def classify_planet(planet: dict, age_gyr: float, snow_line_au: float,
                     hz_inner_au: float, hz_outer_au: float) -> dict:
    return classify_body(
        body_type=planet["type"], a_au=planet["a_au"], e=planet["e"],
        mass_earth=planet["mass_earth"], radius_earth=planet["radius_earth"],
        age_gyr=age_gyr, snow_line_au=snow_line_au,
        hz_inner_au=hz_inner_au, hz_outer_au=hz_outer_au,
    )


def classify_moon(moon: dict, parent_planet_a_au: float, age_gyr: float,
                   snow_line_au: float, hz_inner_au: float, hz_outer_au: float) -> dict:
    # Moons have no eccentricity field today, so the Class Q trigger can
    # never fire for a moon (accepted as planet-only; see PROJECT.md).
    return classify_body(
        body_type="terrestrial", a_au=parent_planet_a_au, e=0.0,
        mass_earth=moon["mass_earth"], radius_earth=moon["radius_earth"],
        age_gyr=age_gyr, snow_line_au=snow_line_au,
        hz_inner_au=hz_inner_au, hz_outer_au=hz_outer_au, is_moon=True,
    )
