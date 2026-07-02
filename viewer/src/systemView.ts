import * as THREE from "three";
import type { StarSystem, Planet } from "./types";
import { colorForPlanetType, colorForZoneKind, type ZoneKind } from "./colors";
import { planetVisualRadiusAu, starVisualRadiusAu } from "./sizes";
import { createStarObject } from "./starMesh";

export interface SystemViewHandle {
  group: THREE.Group;
  pickableMeshes: THREE.Object3D[];
}

export interface ZoneInfo {
  kind: ZoneKind;
  inner_au: number;
  outer_au: number;
}

function circlePoints(radiusAu: number, segments = 128): THREE.Vector3[] {
  const points: THREE.Vector3[] = [];
  for (let i = 0; i < segments; i++) {
    const theta = (i / segments) * Math.PI * 2;
    points.push(new THREE.Vector3(Math.cos(theta) * radiusAu, 0, Math.sin(theta) * radiusAu));
  }
  return points;
}

function createZoneRing(innerAu: number, outerAu: number, kind: ZoneKind): { object: THREE.Group; pickable: THREE.Mesh } {
  const { outline, fill } = colorForZoneKind(kind);
  const group = new THREE.Group();

  const fillMesh = new THREE.Mesh(
    new THREE.RingGeometry(innerAu, outerAu, 128),
    new THREE.MeshBasicMaterial({ color: fill, transparent: true, opacity: 0.55, side: THREE.DoubleSide })
  );
  fillMesh.rotation.x = Math.PI / 2;
  const zoneInfo: ZoneInfo = { kind, inner_au: innerAu, outer_au: outerAu };
  fillMesh.userData.zone = zoneInfo;
  group.add(fillMesh);

  for (const radius of [innerAu, outerAu]) {
    const outlineLine = new THREE.LineLoop(
      new THREE.BufferGeometry().setFromPoints(circlePoints(radius)),
      new THREE.LineBasicMaterial({ color: outline, transparent: true, opacity: 0.9 })
    );
    group.add(outlineLine);
  }

  return { object: group, pickable: fillMesh };
}

function orbitPoints(a: number, e: number, incDeg: number, segments = 128): THREE.Vector3[] {
  const b = a * Math.sqrt(1 - e * e);
  const incRad = (incDeg * Math.PI) / 180;
  const points: THREE.Vector3[] = [];
  for (let i = 0; i <= segments; i++) {
    const theta = (i / segments) * Math.PI * 2;
    const x = a * Math.cos(theta) - a * e; // focus (star) at origin
    const z = b * Math.sin(theta);
    const y = z * Math.sin(incRad);
    const zTilted = z * Math.cos(incRad);
    points.push(new THREE.Vector3(x, y, zTilted));
  }
  return points;
}

function positionAtPeriapsis(a: number, e: number, incDeg: number): THREE.Vector3 {
  const incRad = (incDeg * Math.PI) / 180;
  const x = a * (1 - e);
  return new THREE.Vector3(x, 0, 0).applyAxisAngle(new THREE.Vector3(1, 0, 0), incRad);
}

export function buildSystemView(star: StarSystem): SystemViewHandle {
  const group = new THREE.Group();
  const pickableMeshes: THREE.Object3D[] = [];

  const system = star.planetary_system;
  const maxA = Math.max(1, ...system.bodies.map((b) => b.a_au), system.habitable_zone_au.outer);

  // Central star
  const starGeom = new THREE.SphereGeometry(1, 24, 16);
  const starRadiusAu = starVisualRadiusAu(star.radius_solar ?? 1, maxA);
  const starObject = createStarObject(star, starRadiusAu, starGeom);
  group.add(starObject);
  pickableMeshes.push(starObject);

  // Habitable zone band
  const hz = system.habitable_zone_au;
  if (hz.outer > hz.inner) {
    const { object, pickable } = createZoneRing(hz.inner, hz.outer, "habitable");
    group.add(object);
    pickableMeshes.push(pickable);
  }

  // Asteroid belts / Kuiper belts
  for (const belt of system.belts) {
    const { object, pickable } = createZoneRing(belt.inner_au, belt.outer_au, belt.type);
    group.add(object);
    pickableMeshes.push(pickable);
  }

  // Planets + orbits
  for (const planet of system.bodies) {
    const pts = orbitPoints(planet.a_au, planet.e, planet.inc_deg);
    const orbitLine = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(pts),
      new THREE.LineBasicMaterial({ color: 0x556677, transparent: true, opacity: 0.6 })
    );
    group.add(orbitLine);

    const radiusAu = planetVisualRadiusAu(planet.radius_earth, maxA);
    const planetMesh = new THREE.Mesh(
      new THREE.SphereGeometry(1, 20, 14),
      new THREE.MeshBasicMaterial({ color: colorForPlanetType(planet.type) })
    );
    planetMesh.scale.setScalar(radiusAu);
    const pos = positionAtPeriapsis(planet.a_au, planet.e, planet.inc_deg);
    planetMesh.position.copy(pos);
    planetMesh.userData.planet = planet as Planet;
    planetMesh.userData.star = star;
    group.add(planetMesh);
    pickableMeshes.push(planetMesh);

    // Moons: shown as tiny offset dots near the planet (not to orbital scale).
    planet.moons.forEach((moon, i) => {
      const moonMesh = new THREE.Mesh(
        new THREE.SphereGeometry(1, 10, 8),
        new THREE.MeshBasicMaterial({ color: 0xaaaaaa })
      );
      const moonRadius = Math.max(radiusAu * 0.25, 0.003);
      moonMesh.scale.setScalar(moonRadius);
      const angle = (i / Math.max(planet.moons.length, 1)) * Math.PI * 2;
      const offset = radiusAu * 2.5;
      moonMesh.position.copy(pos).add(new THREE.Vector3(Math.cos(angle) * offset, 0, Math.sin(angle) * offset));
      moonMesh.userData.moon = moon;
      moonMesh.userData.planet = planet;
      moonMesh.userData.star = star;
      group.add(moonMesh);
      pickableMeshes.push(moonMesh);
    });
  }

  return { group, pickableMeshes };
}
