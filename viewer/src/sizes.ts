// Real astronomical size ratios (a star is ~1e-8 ly in radius; a planet is
// ~1e-4 AU) are far too small to render as literal-scale spheres alongside
// literal-scale distances. Sizes below are symbolic/log-scaled for
// visibility — only *positions/orbits* are physically to scale, not body
// radii. This mirrors how virtually every real astronomy visualization tool
// handles the same problem.

export function starVisualRadiusLy(radiusSolar: number): number {
  const r = Math.max(radiusSolar, 1e-4);
  return clamp(0.15 + 0.12 * Math.log10(r + 1), 0.1, 0.6);
}

export function planetVisualRadiusAu(radiusEarth: number, systemScaleAu: number): number {
  const r = Math.max(radiusEarth, 1e-3);
  const base = 0.01 + 0.012 * Math.log10(r + 1);
  return clamp(base, 0.006, 0.05) * Math.max(systemScaleAu / 5, 1);
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}
