import type { StarSystem } from "./types";

// Approximate true-color temperatures for main-sequence/giant spectral
// classes, plus stand-in colors for remnants (not physically "colored" in
// the same sense, but visually distinct and conventional for this kind of
// display: pale blue-white for white dwarfs, blue-white for neutron stars,
// dark violet-grey for black holes).
const CLASS_COLORS: Record<string, number> = {
  O: 0x9bb0ff,
  B: 0xaabfff,
  A: 0xcad7ff,
  F: 0xf8f7ff,
  G: 0xfff4ea,
  K: 0xffd2a1,
  M: 0xffcc6f,
  D: 0xdce6ff,
  N: 0xbfd7ff,
  B_hole: 0x4b3b57,
};

export function colorForStar(star: StarSystem): number {
  if (star.stage === "black_hole") return CLASS_COLORS.B_hole;
  if (star.stage === "neutron_star") return CLASS_COLORS.N;
  const letter = (star.spectral_type ?? "").charAt(0).toUpperCase();
  return CLASS_COLORS[letter] ?? 0xffffff;
}

const PLANET_TYPE_COLORS: Record<string, number> = {
  terrestrial: 0x8c6d4f,
  sub_neptune: 0x6fa8c9,
  gas_giant: 0xd8a468,
  ice_giant: 0x6f9bd8,
  dwarf_planet: 0x999999,
};

export function colorForPlanetType(type: string): number {
  return PLANET_TYPE_COLORS[type] ?? 0xffffff;
}
