import * as THREE from "three";
import type { SectorData } from "./types";
import { starVisualRadiusLy } from "./sizes";
import { createStarObject } from "./starMesh";

export interface SectorViewHandle {
  group: THREE.Group;
  pickableMeshes: THREE.Object3D[];
}

export function buildSectorView(data: SectorData): SectorViewHandle {
  const group = new THREE.Group();
  const pickableMeshes: THREE.Object3D[] = [];

  const geometry = new THREE.SphereGeometry(1, 16, 12);

  for (const star of data.stars) {
    const radius = starVisualRadiusLy(star.radius_solar ?? 1);
    const starObject = createStarObject(star, radius, geometry);
    starObject.position.set(star.position_ly.x, star.position_ly.y, star.position_ly.z);

    group.add(starObject);
    pickableMeshes.push(starObject);
  }

  // A faint wireframe box showing the sector's 20 ly cube boundary for scale.
  const half = data.region.size_ly / 2;
  const boxGeom = new THREE.BoxGeometry(half * 2, half * 2, half * 2);
  const boxEdges = new THREE.EdgesGeometry(boxGeom);
  const boxLines = new THREE.LineSegments(
    boxEdges,
    new THREE.LineBasicMaterial({ color: 0x334455, transparent: true, opacity: 0.4 })
  );
  group.add(boxLines);

  return { group, pickableMeshes };
}
