import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';

export const output = new URL('../../../art/item/0005-orthographic-v2/', import.meta.url);
const textureRoot = new URL('../first-five-v1/textures/', output);

async function readJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status} · ${url.pathname}`);
  return response.json();
}

export const spec = readJSON(new URL('design.json', import.meta.url));
const approved = spec.then(async design => (await readJSON(new URL(design.front, output))).design);
const stoneMaps = new Map();
const loader = new THREE.TextureLoader();

function stone(lod, condition) {
  const key = `${lod}/stone-${condition}`;
  if (!stoneMaps.has(key)) {
    stoneMaps.set(key, Promise.all(['albedo', 'normal', 'orm'].map(channel =>
      loader.loadAsync(new URL(`${key}-${channel}.png`, textureRoot).href)
    )).then(([map, normalMap, orm]) => {
      map.colorSpace = THREE.SRGBColorSpace;
      for (const texture of [map, normalMap, orm]) {
        texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
        texture.anisotropy = 8;
      }
      const material = new THREE.MeshStandardMaterial({
        name: `Dressed limestone · ${condition}`, color: condition === 'aged' ? '#a1b2ab' : '#bac5c0',
        map, normalMap,
        roughnessMap: orm, metalnessMap: orm, aoMap: orm,
        aoMapIntensity: .85, roughness: 1, metalness: 1,
      });
      material.normalScale.setScalar(condition === 'aged' ? 1 : .65);
      material.userData = { uvGroup: 'mineral', hueChannel: 'baseColor', condition };
      return material;
    }).catch(error => {
      stoneMaps.delete(key);
      throw error;
    }));
  }
  return stoneMaps.get(key);
}

function ellipse(oval, from, to, segments) {
  return Array.from({ length: segments + 1 }, (_, index) => {
    const angle = THREE.MathUtils.lerp(from, to, index / segments);
    const x = oval.rx * Math.cos(angle);
    return [Math.abs(x) < 1e-8 ? 0 : x, oval.cy + oval.ry * Math.sin(angle)];
  });
}

function crossing(points, height) {
  const index = points.findIndex(([, y]) => y < height);
  const previous = points[index - 1];
  const next = points[index];
  const ratio = (height - previous[1]) / (next[1] - previous[1]);
  return [THREE.MathUtils.lerp(previous[0], next[0], ratio), height];
}

export function frontContour(design, arcSegments) {
  const topY = design.beamUpper[0][1];
  const bottomY = design.beamLower.at(-1)[1];
  const outer = design.outerEllipse;
  const outline = [
    ...ellipse(outer, Math.PI / 2, Math.asin((topY - outer.cy) / outer.ry), arcSegments),
    ...design.beamUpper.slice(1),
    ...design.beamLower.slice(0, -1),
    crossing(design.stemSide, bottomY),
    ...design.stemSide.slice(1).filter(([, y]) => y < bottomY),
    ...ellipse(design.innerEllipse, -Math.PI / 2, Math.PI / 2, arcSegments),
  ];
  return outline.map(([x, y]) => new THREE.Vector2(x / 1000, y / 1000));
}

function inwardOffset(previous, point, next) {
  const enter = point.clone().sub(previous).normalize();
  const exit = next.clone().sub(point).normalize();
  const a = new THREE.Vector2(enter.y, -enter.x);
  const b = new THREE.Vector2(exit.y, -exit.x);
  if (point.x === 0) {
    const exposed = previous.x === 0 ? b : a;
    return new THREE.Vector2(0, Math.sign(exposed.y));
  }
  return a.clone().add(b).divideScalar(Math.max(.8, 1 + a.dot(b)));
}

function loft(outline, depth, bevel, lod) {
  const radius = depth / 2;
  const steps = lod === 'high' ? 3 : 1;
  const directions = outline.map((point, i) =>
    inwardOffset(outline.at(i - 1), point, outline[(i + 1) % outline.length]));
  const faceProfiles = Array.from({ length: steps + 1 }, (_, i) => {
    const angle = Math.PI * .5 * i / steps;
    return [radius - bevel + bevel * Math.sin(angle), bevel * (1 - Math.cos(angle))];
  });
  const profiles = [...faceProfiles.toReversed().map(([z, inset]) => [-z, inset]), ...faceProfiles];
  const rings = profiles.map(([z, inset]) => outline.map((point, i) => {
    const { x, y } = point.clone().addScaledVector(directions[i], inset);
    return new THREE.Vector3(x, y, z);
  }));
  const positions = [], normals = [], uvs = [];
  let perimeter = 0;
  const stations = outline.map((point, index) => {
    const start = perimeter;
    perimeter += point.distanceTo(outline[(index + 1) % outline.length]);
    return start;
  });

  function face(points, uv, smooth) {
    const [a, b, c] = points;
    const normal = b.clone().sub(a).cross(c.clone().sub(a)).normalize();
    for (const [i, point] of points.entries()) {
      positions.push(...point);
      normals.push(...(smooth?.[i] ?? normal));
      uvs.push(...uv[i]);
    }
  }

  for (const [layer, ring] of [[0, rings[0]], [rings.length - 1, rings.at(-1)]]) {
    const plane = ring.map(({ x, y }) => new THREE.Vector2(x, y));
    for (const triangle of THREE.ShapeUtils.triangulateShape(plane, [])) {
      const points = (layer === 0 ? triangle.toReversed() : triangle).map(i => ring[i]);
      face(points, points.map(({ x, y }) => [x / .58, y / .58]));
    }
  }

  function sideNormal(layer, vertex, edge) {
    const prev = outline[edge], next = outline[(edge + 1) % outline.length];
    if (prev.x === 0 && next.x === 0) return new THREE.Vector3(-1, 0, 0);
    const tangent = next.clone().sub(prev).normalize();
    const smooth = directions[vertex].clone().normalize().negate();
    const outward = lod === 'high' && outline[vertex].x !== 0 ?
      smooth : new THREE.Vector2(-tangent.y, tangent.x);
    const end = profiles[layer][0];
    const angle = Math.asin(THREE.MathUtils.clamp((Math.abs(end) - (radius - bevel)) / bevel, 0, 1));
    return new THREE.Vector3(outward.x * Math.cos(angle), outward.y * Math.cos(angle),
      Math.sign(end) * Math.sin(angle)).normalize();
  }

  for (let layer = 0; layer < rings.length - 1; layer++) {
    for (const [i, a] of rings[layer].entries()) {
      const j = (i + 1) % outline.length;
      const b = rings[layer][j], c = rings[layer + 1][j], d = rings[layer + 1][i];
      const start = stations[i] / .58, end = (j === 0 ? perimeter : stations[j]) / .58;
      const uv = [[start, a.z / .58], [end, b.z / .58], [end, c.z / .58], [start, d.z / .58]];
      const n = [sideNormal(layer, i, i), sideNormal(layer, j, i),
        sideNormal(layer + 1, j, i), sideNormal(layer + 1, i, i)];
      face([a, c, b], [uv[0], uv[2], uv[1]], [n[0], n[2], n[1]]);
      face([a, d, c], [uv[0], uv[3], uv[2]], [n[0], n[3], n[2]]);
    }
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geometry.computeBoundingBox();
  return geometry;
}

export async function buildModel(lod = 'high', condition = 'aged', hue = '', bare = false) {
  if (!['high', 'low'].includes(lod) || !['new', 'aged'].includes(condition)) {
    throw new Error('无效的模型档位或磨损状态。');
  }
  const [meta, design] = await Promise.all([spec, approved]);
  const contour = frontContour(design, lod === 'high' ? 62 : 20);
  const bevel = meta.sideAndPlan[`${lod}BevelM`];
  const material = bare ? new THREE.MeshStandardMaterial({ color: '#9f9d96', roughness: .93 }) :
    await stone(lod, condition);
  const mesh = new THREE.Mesh(loft(contour, meta.dimensionsM.depth, bevel, lod), material);
  mesh.name = 'Stone · right half at X=0';
  const model = new THREE.Group();
  model.name = '0x0005 · Ankh · orthographic-v2';
  model.rotation.y = THREE.MathUtils.degToRad(meta.placement.yawDeg);
  model.userData = { graphic: meta.graphic, version: meta.version, lod, condition, hue: hue || null,
    placement: meta.placement, dimensionsM: meta.dimensionsM, dyeChannel: 'stone/baseColor' };
  model.add(mesh);
  if (!bare) applyComponentHue(model, 'stone', hue);
  return model;
}

export async function exportModel(lod, condition, hue = '') {
  const model = await buildModel(lod, condition, hue);
  try {
    return await new GLTFExporter().parseAsync(model, { binary: true });
  } finally {
    model.children[0].geometry.dispose();
    if (hue) model.children[0].material.dispose();
  }
}
