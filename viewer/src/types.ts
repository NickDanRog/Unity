export interface Vec3 {
  x: number;
  y: number;
  z: number;
}

export interface PlanetaryClass {
  code: string;
  title: string;
  description: string;
  lifeforms: string;
  placement_note: string | null;
}

export interface Moon {
  id: string;
  name: string;
  mass_earth: number;
  radius_earth: number;
  orbit_radius_au: number;
  period_days: number;
  planetary_class: PlanetaryClass;
}

export type PlanetType =
  | "terrestrial"
  | "sub_neptune"
  | "gas_giant"
  | "ice_giant"
  | "dwarf_planet";

export interface Planet {
  id: string;
  name: string;
  type: PlanetType;
  a_au: number;
  e: number;
  inc_deg: number;
  period_days: number;
  mass_earth: number;
  radius_earth: number;
  moons: Moon[];
  planetary_class: PlanetaryClass;
}

export interface Belt {
  id: string;
  type: "asteroid_belt" | "kuiper_belt";
  inner_au: number;
  outer_au: number;
}

export interface PlanetarySystem {
  habitable_zone_au: { inner: number; outer: number };
  bodies: Planet[];
  belts: Belt[];
}

export type StellarStage =
  | "main_sequence"
  | "giant"
  | "white_dwarf"
  | "neutron_star"
  | "black_hole";

export interface StellarComponent {
  stage: StellarStage;
  spectral_type: string;
  mass_solar: number;
  zams_mass_solar: number;
  radius_solar: number;
  luminosity_solar: number;
  temperature_k: number;
  age_gyr: number | null;
  metallicity_fe_h: number | null;
  separation_au?: number;
  eccentricity?: number;
}

export interface StarSystem extends StellarComponent {
  id: string;
  name: string | null;
  source: "hyg" | "procedural";
  hyg_catalog_id: number | null;
  position_ly: Vec3;
  multiplicity: "single" | "binary" | "multiple";
  companions: StellarComponent[];
  planetary_system: PlanetarySystem;
  distance_from_sol_ly?: number;
}

export interface SectorData {
  schema_version: string;
  generator_version: string;
  sector_id: string;
  name: string;
  seed: number;
  generated_at: string;
  region: {
    shape: string;
    size_ly: number;
    center_galactic: { l_deg: number; b_deg: number; distance_from_sol_ly: number };
  };
  stars: StarSystem[];
}
