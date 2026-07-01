import "./style.css";
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import type { SectorData, StarSystem } from "./types";
import { buildSectorView } from "./sectorView";
import { buildSystemView } from "./systemView";

const SECTOR_JSON_URL = "/data/sector_042.json";

const app = document.querySelector<HTMLDivElement>("#app")!;
app.innerHTML = `
  <div id="canvas-container"></div>
  <div id="ui-overlay">
    <div id="header">
      <span id="sector-title">Loading...</span>
      <button id="back-button" style="display:none">&larr; Back to sector</button>
    </div>
    <div id="info-panel"></div>
  </div>
  <div id="star-tooltip"></div>
`;

const canvasContainer = document.querySelector<HTMLDivElement>("#canvas-container")!;
const sectorTitleEl = document.querySelector<HTMLSpanElement>("#sector-title")!;
const backButton = document.querySelector<HTMLButtonElement>("#back-button")!;
const infoPanel = document.querySelector<HTMLDivElement>("#info-panel")!;
const tooltip = document.querySelector<HTMLDivElement>("#star-tooltip")!;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x05050a);

const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.001, 10000);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(window.devicePixelRatio);
canvasContainer.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

let currentGroup: THREE.Group | null = null;
let pickableMeshes: THREE.Object3D[] = [];
let currentView: "sector" | "system" = "sector";
let sectorData: SectorData;

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();

renderer.domElement.addEventListener("click", (event) => {
  pointer.x = (event.clientX / window.innerWidth) * 2 - 1;
  pointer.y = -(event.clientY / window.innerHeight) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickableMeshes, true);
  if (hits.length === 0) return;
  const obj = hits[0].object;

  if (currentView === "sector" && obj.userData.star) {
    showSystemView(obj.userData.star as StarSystem);
  } else if (currentView === "system") {
    if (obj.userData.moon) {
      showMoonInfo(obj.userData.moon, obj.userData.planet, obj.userData.star);
    } else if (obj.userData.planet) {
      showPlanetInfo(obj.userData.planet, obj.userData.star);
    } else if (obj.userData.star) {
      showStarInfo(obj.userData.star);
    }
  }
});

renderer.domElement.addEventListener("pointermove", (event) => {
  if (currentView !== "sector") {
    hideTooltip();
    return;
  }
  pointer.x = (event.clientX / window.innerWidth) * 2 - 1;
  pointer.y = -(event.clientY / window.innerHeight) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickableMeshes, true);
  const hit = hits.find((h) => h.object.userData.star);
  if (hit) {
    showTooltip(hit.object.userData.star as StarSystem, event.clientX, event.clientY);
  } else {
    hideTooltip();
  }
});

renderer.domElement.addEventListener("pointerleave", hideTooltip);

backButton.addEventListener("click", () => showSectorView());

function clearScene() {
  if (currentGroup) {
    scene.remove(currentGroup);
  }
  pickableMeshes = [];
  hideTooltip();
}

function showTooltip(star: StarSystem, clientX: number, clientY: number) {
  const dist = star.distance_from_sol_ly != null ? `${star.distance_from_sol_ly.toFixed(1)} ly from Sol` : null;
  tooltip.innerHTML = `
    <strong>${star.name ?? star.id}</strong><br/>
    ${star.stage.replace("_", " ")} &middot; ${star.spectral_type}<br/>
    ${star.mass_solar.toFixed(2)} M&#9737; &middot; ${star.radius_solar.toFixed(2)} R&#9737;<br/>
    ${star.planetary_system.bodies.length} planet(s)${dist ? `<br/>${dist}` : ""}
  `;
  tooltip.style.left = `${clientX + 16}px`;
  tooltip.style.top = `${clientY + 16}px`;
  tooltip.style.display = "block";
  renderer.domElement.style.cursor = "pointer";
}

function hideTooltip() {
  tooltip.style.display = "none";
  renderer.domElement.style.cursor = "default";
}

function showSectorView() {
  clearScene();
  currentView = "sector";
  backButton.style.display = "none";
  sectorTitleEl.textContent = `${sectorData.name} — ${sectorData.stars.length} star systems (seed ${sectorData.seed})`;
  infoPanel.innerHTML = `<p class="hint">Click a star to view its system.</p>`;

  const { group, pickableMeshes: meshes } = buildSectorView(sectorData);
  currentGroup = group;
  pickableMeshes = meshes;
  scene.add(group);

  camera.position.set(0, sectorData.region.size_ly * 0.6, sectorData.region.size_ly * 0.9);
  controls.target.set(0, 0, 0);
  controls.update();
}

function showSystemView(star: StarSystem) {
  clearScene();
  currentView = "system";
  backButton.style.display = "inline-block";
  sectorTitleEl.textContent = star.name ?? star.id;
  showStarInfo(star);

  const { group, pickableMeshes: meshes } = buildSystemView(star);
  currentGroup = group;
  pickableMeshes = meshes;
  scene.add(group);

  const maxA = Math.max(1, ...star.planetary_system.bodies.map((b) => b.a_au));
  camera.position.set(0, maxA * 0.7, maxA * 1.2);
  controls.target.set(0, 0, 0);
  controls.update();
}

function showStarInfo(star: StarSystem) {
  const age = star.age_gyr != null ? `${star.age_gyr.toFixed(2)} Gyr` : "unknown";
  const metallicity = star.metallicity_fe_h != null ? star.metallicity_fe_h.toFixed(2) : "unknown";
  infoPanel.innerHTML = `
    <h3>${star.name ?? star.id}</h3>
    <table>
      <tr><td>Source</td><td>${star.source}</td></tr>
      <tr><td>Stage</td><td>${star.stage}</td></tr>
      <tr><td>Spectral type</td><td>${star.spectral_type}</td></tr>
      <tr><td>Mass</td><td>${star.mass_solar.toFixed(3)} M&#9737;</td></tr>
      <tr><td>Radius</td><td>${star.radius_solar.toFixed(3)} R&#9737;</td></tr>
      <tr><td>Luminosity</td><td>${star.luminosity_solar.toExponential(2)} L&#9737;</td></tr>
      <tr><td>Temperature</td><td>${star.temperature_k.toFixed(0)} K</td></tr>
      <tr><td>Age</td><td>${age}</td></tr>
      <tr><td>Metallicity [Fe/H]</td><td>${metallicity}</td></tr>
      <tr><td>Multiplicity</td><td>${star.multiplicity}</td></tr>
      <tr><td>Planets</td><td>${star.planetary_system.bodies.length}</td></tr>
    </table>
    <p class="hint">Click a planet to see its details.</p>
  `;
}

function showPlanetInfo(planet: any, star: StarSystem) {
  const pc = planet.planetary_class;
  infoPanel.innerHTML = `
    <h3>${star.name ?? star.id} ${planet.id}</h3>
    <table>
      <tr><td>Type</td><td>${planet.type.replace("_", " ")}</td></tr>
      <tr><td>Semi-major axis</td><td>${planet.a_au.toFixed(3)} AU</td></tr>
      <tr><td>Eccentricity</td><td>${planet.e.toFixed(3)}</td></tr>
      <tr><td>Inclination</td><td>${planet.inc_deg.toFixed(2)}&deg;</td></tr>
      <tr><td>Orbital period</td><td>${planet.period_days.toFixed(1)} days</td></tr>
      <tr><td>Mass</td><td>${planet.mass_earth.toFixed(3)} M&#8853;</td></tr>
      <tr><td>Radius</td><td>${planet.radius_earth.toFixed(3)} R&#8853;</td></tr>
      <tr><td>Class</td><td>${pc.code} &mdash; ${pc.title}${pc.placement_note ? ` (${pc.placement_note})` : ""}</td></tr>
      <tr><td>Description</td><td>${pc.description}</td></tr>
      <tr><td>Lifeforms</td><td>${pc.lifeforms}</td></tr>
      <tr><td>Moons</td><td>${planet.moons.length}</td></tr>
    </table>
    <button id="back-to-star" class="link-button">&larr; back to ${star.name ?? star.id}</button>
  `;
  document.querySelector("#back-to-star")?.addEventListener("click", () => showStarInfo(star));
}

function showMoonInfo(moon: any, planet: any, star: StarSystem) {
  const pc = moon.planetary_class;
  infoPanel.innerHTML = `
    <h3>${star.name ?? star.id} ${planet.id} ${moon.id}</h3>
    <table>
      <tr><td>Orbit radius</td><td>${moon.orbit_radius_au.toFixed(5)} AU</td></tr>
      <tr><td>Orbital period</td><td>${moon.period_days.toFixed(2)} days</td></tr>
      <tr><td>Mass</td><td>${moon.mass_earth.toFixed(5)} M&#8853;</td></tr>
      <tr><td>Radius</td><td>${moon.radius_earth.toFixed(3)} R&#8853;</td></tr>
      <tr><td>Class</td><td>${pc.code} &mdash; ${pc.title}${pc.placement_note ? ` (${pc.placement_note})` : ""}</td></tr>
      <tr><td>Description</td><td>${pc.description}</td></tr>
      <tr><td>Lifeforms</td><td>${pc.lifeforms}</td></tr>
    </table>
    <button id="back-to-planet" class="link-button">&larr; back to ${planet.id}</button>
  `;
  document.querySelector("#back-to-planet")?.addEventListener("click", () => showPlanetInfo(planet, star));
}

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}

fetch(SECTOR_JSON_URL)
  .then((res) => {
    if (!res.ok) throw new Error(`Failed to load ${SECTOR_JSON_URL}: ${res.status}`);
    return res.json();
  })
  .then((data: SectorData) => {
    sectorData = data;
    showSectorView();
    animate();
  })
  .catch((err) => {
    sectorTitleEl.textContent = "Failed to load sector data";
    infoPanel.innerHTML = `<p class="error">${err.message}</p>`;
    console.error(err);
  });
