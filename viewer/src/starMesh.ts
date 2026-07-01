import * as THREE from "three";
import type { StarSystem } from "./types";
import { getStarColorInfo } from "./colors";

/**
 * Builds the renderable object for a star at the given visual radius.
 * Most stars are a single flat-colored sphere. Neutron stars and black
 * holes get a two-sphere "outline" treatment (a slightly larger sphere in
 * the outline color behind a smaller interior-colored sphere) since a flat
 * MeshBasicMaterial sphere has no lighting to otherwise convey a rim.
 *
 * Returns an Object3D (a single Mesh, or a Group of two for outlined
 * stars) with `userData.star` set on every pickable child so sector/system
 * view raycasting (with `recursive: true`) resolves correctly either way.
 */
export function createStarObject(
  star: StarSystem,
  radius: number,
  geometry: THREE.SphereGeometry
): THREE.Object3D {
  const colorInfo = getStarColorInfo(star);

  if (colorInfo.kind === "simple") {
    const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ color: colorInfo.color }));
    mesh.scale.setScalar(radius);
    mesh.userData.star = star;
    return mesh;
  }

  const group = new THREE.Group();
  // Outline sphere renders only its back-facing surface (BackSide), which
  // — because it's larger than the interior sphere — peeks out just beyond
  // the interior sphere's silhouette as a rim, instead of fully occluding it
  // the way a same-sided larger sphere would.
  const outlineMesh = new THREE.Mesh(
    geometry,
    new THREE.MeshBasicMaterial({ color: colorInfo.outline, side: THREE.BackSide })
  );
  outlineMesh.scale.setScalar(radius * 1.18);
  outlineMesh.userData.star = star;

  const interiorMesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ color: colorInfo.interior }));
  interiorMesh.scale.setScalar(radius);
  interiorMesh.userData.star = star;

  group.add(outlineMesh);
  group.add(interiorMesh);
  group.userData.star = star;
  return group;
}
