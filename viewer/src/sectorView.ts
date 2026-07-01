import * as THREE from "three";
import type { SectorData, StarSystem } from "./types";
import { colorForStar } from "./colors";
import { starVisualRadiusLy } from "./sizes";

export interface SectorViewHandle {
  group: THREE.Group;
  pickableMeshes: THREE.Mesh[];
}

export function buildSectorView(data: SectorData): SectorViewHandle {
  const group = new THREE.Group();
  const pickableMeshes: THREE.Mesh[] = [];

  const geometry = new THREE.SphereGeometry(1, 16, 12);

  for (const star of data.stars) {
    const color = colorForStar(star);
    const material = new THREE.MeshBasicMaterial({ color });
    const mesh = new THREE.Mesh(geometry, material);

    const radius = starVisualRadiusLy(star.radius_solar ?? 1);
    mesh.scale.setScalar(radius);
    mesh.position.set(star.position_ly.x, star.position_ly.y, star.position_ly.z);
    mesh.userData.star = star as StarSystem;

    group.add(mesh);
    pickableMeshes.push(mesh);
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
