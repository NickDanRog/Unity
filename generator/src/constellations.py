"""IAU constellation reference data and star-designation helpers.

Provides the pieces needed to turn a star (real catalog row or procedurally
generated) into an approachable, real-astronomy-style name:

- IAU_CONSTELLATION_GENITIVE: standard IAU constellation abbreviation -> Latin
  genitive name, for all 88 modern constellations. This is fixed reference
  data (identical in every star atlas/planetarium), not derived from HYG.
- clean_bf_designation(): parses HYG's irregular `bf` (Bayer/Flamsteed) field
  into a normalized "<number|Greek letter> <genitive constellation>" string.
- constellation_for_position() / constellations_for_positions(): given a
  Sol-centric equatorial position, return the IAU constellation abbreviation
  the star would appear in as seen from Earth (wraps
  astropy.coordinates.get_constellation).
- DesignationRegistry: hands out sequential Flamsteed-style numbers per
  constellation for procedurally generated stars, avoiding collisions with
  real catalog stars' genuine Flamsteed numbers already used in the sector.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
from astropy.coordinates import SkyCoord, get_constellation
import astropy.units as u

IAU_CONSTELLATION_GENITIVE: dict[str, str] = {
    "And": "Andromedae", "Ant": "Antliae", "Aps": "Apodis", "Aqr": "Aquarii",
    "Aql": "Aquilae", "Ara": "Arae", "Ari": "Arietis", "Aur": "Aurigae",
    "Boo": "Boötis", "Cae": "Caeli", "Cam": "Camelopardalis", "Cnc": "Cancri",
    "CVn": "Canum Venaticorum", "CMa": "Canis Majoris", "CMi": "Canis Minoris",
    "Cap": "Capricorni", "Car": "Carinae", "Cas": "Cassiopeiae",
    "Cen": "Centauri", "Cep": "Cephei", "Cet": "Ceti",
    "Cha": "Chamaeleontis", "Cir": "Circini", "Col": "Columbae",
    "Com": "Comae Berenices", "CrA": "Coronae Australis",
    "CrB": "Coronae Borealis", "Crv": "Corvi", "Crt": "Crateris",
    "Cru": "Crucis", "Cyg": "Cygni", "Del": "Delphini", "Dor": "Doradus",
    "Dra": "Draconis", "Equ": "Equulei", "Eri": "Eridani", "For": "Fornacis",
    "Gem": "Geminorum", "Gru": "Gruis", "Her": "Herculis",
    "Hor": "Horologii", "Hya": "Hydrae", "Hyi": "Hydri", "Ind": "Indi",
    "Lac": "Lacertae", "Leo": "Leonis", "LMi": "Leonis Minoris",
    "Lep": "Leporis", "Lib": "Librae", "Lup": "Lupi", "Lyn": "Lyncis",
    "Lyr": "Lyrae", "Men": "Mensae", "Mic": "Microscopii",
    "Mon": "Monocerotis", "Mus": "Muscae", "Nor": "Normae", "Oct": "Octantis",
    "Oph": "Ophiuchi", "Ori": "Orionis", "Pav": "Pavonis", "Peg": "Pegasi",
    "Per": "Persei", "Phe": "Phoenicis", "Pic": "Pictoris", "Psc": "Piscium",
    "PsA": "Piscis Austrini", "Pup": "Puppis", "Pyx": "Pyxidis",
    "Ret": "Reticuli", "Sge": "Sagittae", "Sgr": "Sagittarii",
    "Sco": "Scorpii", "Scl": "Sculptoris", "Sct": "Scuti", "Ser": "Serpentis",
    "Sex": "Sextantis", "Tau": "Tauri", "Tel": "Telescopii",
    "Tri": "Trianguli", "TrA": "Trianguli Australis", "Tuc": "Tucanae",
    "UMa": "Ursae Majoris", "UMi": "Ursae Minoris", "Vel": "Velorum",
    "Vir": "Virginis", "Vol": "Volantis", "Vul": "Vulpeculae",
}

# HYG's `bf` field abbreviates Bayer Greek letters to 2-3 letters (some, like
# Mu/Nu/Xi/Pi, are inherently short). Expanded here for a more presentable
# normalized name.
_GREEK_LETTER_NAMES: dict[str, str] = {
    "Alp": "Alpha", "Bet": "Beta", "Gam": "Gamma", "Del": "Delta",
    "Eps": "Epsilon", "Zet": "Zeta", "Eta": "Eta", "The": "Theta",
    "Iot": "Iota", "Kap": "Kappa", "Lam": "Lambda", "Mu": "Mu", "Nu": "Nu",
    "Xi": "Xi", "Omi": "Omicron", "Pi": "Pi", "Rho": "Rho", "Sig": "Sigma",
    "Tau": "Tau", "Ups": "Upsilon", "Phi": "Phi", "Chi": "Chi", "Psi": "Psi",
    "Ome": "Omega",
}

#   "70    Oph"   -> number=70
#   "79Zet UMa"   -> number=79, greek=Zet
#   "Phi2Lup"     -> greek=Phi, suffix=2 (glued)
#   "65Xi 1Cet"   -> number=65, greek=Xi, suffix=1 (suffix space-separated,
#                    denoting a Xi<sup>1</sup> Ceti-style multi-star Bayer
#                    pair — dropped in favor of the Flamsteed number per the
#                    priority rule below)
_BF_REMAINDER_RE = re.compile(r"^(\d+)?\s*([A-Za-z]{2,3})?\s*(\d)?$")


def clean_bf_designation(raw_bf: str) -> str | None:
    """Normalize HYG's raw `bf` field (e.g. "70    Oph", "79Zet UMa",
    "Phi2Lup") into a "<Flamsteed number|Greek letter> <genitive
    constellation>" string (e.g. "70 Ophiuchi", "Phi Lupi").

    When a star carries both a Flamsteed number and a Bayer letter, the
    Flamsteed number is preferred for consistency with procedurally
    generated stars' naming style. Returns None if the string can't be
    parsed against the known set of 88 constellation abbreviations, so
    callers can fall through to the next naming priority.
    """
    if not raw_bf or not isinstance(raw_bf, str):
        return None
    raw = raw_bf.strip()
    if len(raw) < 3:
        return None

    abbr = raw[-3:]
    genitive = IAU_CONSTELLATION_GENITIVE.get(abbr)
    if genitive is None:
        return None

    remainder = raw[:-3].strip()
    m = _BF_REMAINDER_RE.match(remainder)
    if not m:
        return None

    number, greek_abbr, greek_suffix = m.groups()
    if number:
        return f"{number} {genitive}"
    if greek_abbr:
        greek_name = _GREEK_LETTER_NAMES.get(greek_abbr)
        if greek_name is None:
            return None
        suffix = greek_suffix or ""
        return f"{greek_name}{suffix} {genitive}"
    return None


def constellation_for_position(x_pc: float, y_pc: float, z_pc: float) -> str:
    """Return the IAU short constellation abbreviation for a Sol-centric
    equatorial Cartesian position (same frame/units as the HYG catalog's
    x/y/z columns: parsecs, +X vernal equinox, +Z north celestial pole)."""
    coord = SkyCoord(x=x_pc * u.pc, y=y_pc * u.pc, z=z_pc * u.pc,
                      representation_type="cartesian", frame="icrs")
    return str(get_constellation(coord, short_name=True)).strip()


def constellations_for_positions(xs, ys, zs) -> list[str]:
    """Vectorized batch form of constellation_for_position."""
    coord = SkyCoord(x=np.asarray(xs) * u.pc, y=np.asarray(ys) * u.pc,
                      z=np.asarray(zs) * u.pc, representation_type="cartesian",
                      frame="icrs")
    result = get_constellation(coord, short_name=True)
    return [str(r).strip() for r in np.atleast_1d(result)]


@dataclass
class DesignationRegistry:
    """Hands out Flamsteed-style numbers per constellation for procedurally
    generated stars, avoiding collisions with real catalog stars' genuine
    Flamsteed numbers already used in the same sector."""

    rng: np.random.Generator
    _used: dict[str, set[int]] = field(default_factory=dict)
    _next: dict[str, int] = field(default_factory=dict)

    def seed_used_numbers(self, real_stars: list[dict]) -> None:
        """Pre-mark Flamsteed numbers already used by real catalog stars
        whose name resolved through a parsed Flamsteed designation (e.g.
        "70 Ophiuchi"), keyed by the genitive constellation name."""
        for star in real_stars:
            name = star.get("name")
            if not name:
                continue
            parts = name.split(" ", 1)
            if len(parts) == 2 and parts[0].isdigit():
                number, genitive = int(parts[0]), parts[1]
                self._used.setdefault(genitive, set()).add(number)

    def next_designation(self, constellation_abbr: str) -> tuple[str, int]:
        """Numbers step forward by a random small gap (not a strict +1)
        so a sector with many stars landing in the same constellation
        (common — a small sector subtends a tiny patch of sky) doesn't
        produce an obviously mechanical "1, 2, 3, 4..." run."""
        genitive = IAU_CONSTELLATION_GENITIVE.get(constellation_abbr, constellation_abbr)
        used = self._used.setdefault(genitive, set())
        if genitive not in self._next:
            self._next[genitive] = int(self.rng.integers(1, 6))
        number = self._next[genitive]
        while number in used:
            number += int(self.rng.integers(1, 4))
        used.add(number)
        self._next[genitive] = number + int(self.rng.integers(1, 4))
        return f"{number} {genitive}", number
