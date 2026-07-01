// Real astronomical size ratios (a star is ~1e-8 ly in radius; a planet is
// ~1e-4 AU) are far too small to render as literal-scale spheres alongside
// literal-scale distances. Sizes below are log-scaled from the body's real
// radius for visibility — only *positions/orbits* are physically to scale,
// not body radii — but the log scaling preserves relative size differences
// (a red giant reads as visibly bigger than a red dwarf) rather than
// flattening everything to one blob size. This mirrors how virtually every
// real astronomy visualization tool handles the same problem.

export function starVisualRadiusLy(radiusSolar: number): number {
  const r = Math.max(radiusSolar, 1e-5);
  const value = 0.08 + 0.15 * Math.log10(r * 10 + 1);
  return clamp(value, 0.06, 1.2);
}

export function starVisualRadiusAu(radiusSolar: number, systemScaleAu: number): number {
  const r = Math.max(radiusSolar, 1e-5);
  const value = 0.02 + 0.05 * Math.log10(r * 10 + 1);
  const scaleFactor = Math.max(systemScaleAu / 5, 0.6);
  return clamp(value, 0.015, 0.4) * scaleFactor;
}

export function planetVisualRadiusAu(radiusEarth: number, systemScaleAu: number): number {
  const r = Math.max(radiusEarth, 1e-3);
  const base = 0.01 + 0.012 * Math.log10(r + 1);
  return clamp(base, 0.006, 0.05) * Math.max(systemScaleAu / 5, 1);
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}
