import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';

export const output = new URL('../../../art/item/0006-000f-orthographic-v2/', import.meta.url);
export const cornerOutput = new URL('../0006-material-v3/', output);
export const woodworkOutput = new URL('../0007-000f-material-v3/', output);
export const spec = fetch(new URL('design.json', import.meta.url)).then(response => {
  if (!response.ok) throw new Error('无法读取木墙尺寸。');
  return response.json();
});
const mapRoot = new URL('../next-100-v1/textures/', output);
const textures = new Map();
const loader = new THREE.TextureLoader();

let profiles;
async function materialProfile(graphic) {
  profiles ??= fetch(new URL('material-profiles.json', import.meta.url)).then(response => {
    if (!response.ok) throw new Error('无法读取木构件材质参数。');
    return response.json();
  });
  return (await profiles)[graphic];
}

function pbrMaps(lod, condition, role = 'wood', graphic = '0006') {
  const stock = role === 'wood';
  const name = `${lod}/${role}-${condition}`;
  const key = stock ? name : `${graphic}/${name}`;
  if (!textures.has(key)) {
    const root = stock ? mapRoot : graphic === '0006' ? new URL('textures/', cornerOutput) :
      new URL(`textures/${graphic}/`, woodworkOutput);
    textures.set(key, Promise.all(['albedo', 'normal', 'orm'].map(channel =>
      loader.loadAsync(new URL(`${name}-${channel}.png`, root).href))).then(([map, normalMap, orm]) => {
      map.colorSpace = THREE.SRGBColorSpace;
      for (const texture of [map, normalMap, orm]) {
        texture.wrapT = texture.wrapS = stock ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
        texture.anisotropy = 8;
      }
      return { map, normalMap, aoMap: orm, roughnessMap: orm, metalnessMap: orm };
    }).catch(error => {
      textures.delete(key);
      throw error;
    }));
  }
  return textures.get(key);
}

async function revisedMaterials(graphic, lod, condition, profile) {
  const surfaces = {
    boards: ['Oak · individual planks', .68],
    rails: ['Oak · rubbed rails', .70],
    casing: [graphic === '0006' ? 'Oak · hewn corner post' : 'Oak · hewn post', .76],
    iron: ['Forged iron · cool polished rims', .64],
    window: ['Oak · worn window casing and muntins', .54],
  };
  const roles = profile ? Object.keys(surfaces).filter(role => role in profile || (role === 'iron' && 'steel' in profile)) :
    ['boards', 'rails', 'casing', 'iron'];
  const mats = Object.fromEntries(await Promise.all(roles.map(async role => {
    const [name, relief] = surfaces[role];
    const wood = role !== 'iron';
    const strength = relief * (condition === 'aged' ? 1 : .71);
    const material = new THREE.MeshStandardMaterial({
      name, ...await pbrMaps(lod, condition, role, graphic), roughness: 1, metalness: 1,
      aoMapIntensity: .82, normalScale: new THREE.Vector2(strength, strength),
      userData: wood ? { uvGroup: 'wood', hueChannel: 'baseColor', condition } : { condition },
    });
    return [role, material];
  })));
  return { ...mats,
    backing: new THREE.MeshStandardMaterial({ name: 'Oak · recessed joint core',
      color: condition === 'aged' ? '#29211b' : '#3b2b20', roughness: .96, vertexColors: true, alphaTest: .5 }) };
}

function materials(maps, condition) {
  const wood = (name, color) => new THREE.MeshStandardMaterial({
    name, color, ...maps, roughness: maps ? 1 : .92, metalness: maps ? 1 : 0,
    normalScale: new THREE.Vector2().setScalar(condition === 'aged' ? .85 : .55),
    userData: { uvGroup: 'wood', hueChannel: 'baseColor', condition },
  });
  return {
    boards: wood('Oak · vertical boards', maps ? (condition === 'aged' ? '#beac98' : '#cbbca8') : '#a09382'),
    rails: wood('Oak · fastening rails', maps ? '#e2c5a6' : '#b4a592'),
    casing: wood('Oak · hewn frame and posts', maps ? '#dfc3a5' : '#bca98e'),
    iron: new THREE.MeshStandardMaterial({ name: 'Forged iron heads',
      color: maps ? '#50575b' : '#646360', metalness: maps ? .63 : 0,
      roughness: condition === 'aged' ? .79 : .49 }),
  };
}

function makeTimber(buckets, dimensions, center, mat, grain, radius, transform, high, boardIndex = 0, span = null) {
  const [w, h, d] = dimensions;
  const mesh = high && radius ? new RoundedBoxGeometry(w, h, d, 1, radius) :
    new THREE.BoxGeometry(w, h, d).toNonIndexed();
  const { position, normal, uv } = mesh.attributes;
  const backingMask = mat === 'backing' ? new Float32Array(position.count * 4).fill(1) : null;
  // Use consistent world-scale UVs, with V following the grain on each member.
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
    const nx = Math.abs(normal.getX(i)), ny = Math.abs(normal.getY(i)), nz = Math.abs(normal.getZ(i));
    // The stock core has coplanar caps. Only its recessed long faces supply the joint color.
    if (backingMask) backingMask[i * 4 + 3] = nz;
    if (buckets.backing) {
      const range = mat === 'boards' ? 6 : 1;
      let across = grain === 'x' ? (ny > nz ? z / d : y / h) : (nx > nz ? z / d : x / w);
      let along = grain === 'x' ? (nx > Math.max(ny, nz) ? z / d : x / w) :
        (ny > Math.max(nx, nz) ? z / d : y / h);
      if (span && nz > Math.max(nx, ny)) {
        across = (x + center[0] - span.left) / (span.right - span.left) - .5;
        along = (y + center[1]) / span.height - .5;
      }
      uv.setXY(i, (boardIndex + .5 + across * .948) / range, .5 + along * .97);
    } else if (grain === 'x') uv.setXY(i, (ny > nz ? z : y) / .65 + .21, (nx > Math.max(ny, nz) ? z : x) / 1.06 + .46);
    else uv.setXY(i, (nx > nz ? z : x) / .63 + center[0] * 1.4 + .31,
      (ny > Math.max(nx, nz) ? z : y) / 1.35 + center[1] * .72);
  }
  if (backingMask) mesh.setAttribute('color', new THREE.BufferAttribute(backingMask, 4));
  mesh.translate(...center);
  if (transform) {
    if (transform === 'z') mesh.rotateY(-Math.PI / 2);
    mesh.translate(transform === 'z' ? .58 : 0, 0, transform === 'x' ? .58 : 0);
  }
  buckets[mat].push(mesh);
}

function makeBay(buckets, axis, item, design, high, profile) {
  const { heightM: height, tileM, panelDepthM: depth, postWidthM, railDepthM, railHeightM, windowM } = design;
  const half = tileM / 2;
  const endpoint = item.post?.[axis === 'x' ? 0 : 1];
  const min = -half + (endpoint === -1 ? postWidthM / 2 : 0);
  const max = half - (endpoint === 1 ? postWidthM / 2 : 0);
  function timber(left, right, bottom, top, thickness, mat, grain, bevel = 0, boardIndex = 0, span = null) {
    makeTimber(buckets, [right - left, top - bottom, thickness],
      [(left + right) / 2, (bottom + top) / 2, 0], mat, grain, bevel, axis, high, boardIndex, span);
  }
  const windowHalf = windowM.width / 2;
  // Recess the backing so board joints remain visible while the bay stays opaque.
  const core = buckets.backing ? 'backing' : 'boards';
  if (!item.window) timber(min, max, 0, height, depth - .024, core, 'y');
  else {
    timber(min, max, 0, windowM.bottom, depth - .024, core, 'y');
    timber(min, max, windowM.top, height, depth - .024, core, 'y');
    timber(min, -windowHalf, windowM.bottom, windowM.top, depth - .024, core, 'y');
    timber(windowHalf, max, windowM.bottom, windowM.top, depth - .024, core, 'y');
  }
  const boardEdges = [-half, -.39, -.18, .046, .205, .392, half];
  for (let index = 0; index < boardEdges.length - 1; index++) {
    const left = Math.max(min, boardEdges[index]);
    const right = Math.min(max, boardEdges[index + 1]);
    const joint = index === boardEdges.length - 2 || right === max ? 0 : .004;
    if (right - joint < left + .006) continue;
    const end = right - joint;
    const pattern = profile?.order[index] ?? (axis === 'z' ? [2, 4, 0, 5, 1, 3][index] : index);
    if (!item.window || end <= -windowHalf || left >= windowHalf) {
      timber(left, end, 0, height, depth, 'boards', 'y', .003, pattern);
      continue;
    }
    const span = profile ? {left, right: end, height} : null;
    timber(left, end, 0, windowM.bottom, depth, 'boards', 'y', .003, pattern, span);
    timber(left, end, windowM.top, height, depth, 'boards', 'y', .003, pattern, span);
    if (left < -windowHalf) timber(left, -windowHalf, windowM.bottom, windowM.top, depth, 'boards', 'y', .002, pattern, span);
    if (end > windowHalf) timber(windowHalf, end, windowM.bottom, windowM.top, depth, 'boards', 'y', .002, pattern, span);
  }
  for (const railY of [.067 + railHeightM / 2, height - .067 - railHeightM / 2]) {
    timber(min, max, railY - railHeightM / 2, railY + railHeightM / 2, railDepthM, 'rails', 'x', .009);
    for (const x of [-.455, -.152, .15, .449]) {
      if (x - .021 < min || x + .021 > max) continue;
      for (const sign of [-1, 1]) {
        const size = high ? .035 : .028;
        makeTimber(buckets, [size, size, .014], [x, railY, sign * (railDepthM / 2 + .002)],
          'iron', 'x', .005, axis, high);
      }
    }
  }
  if (!item.window) return;
  const { frame, bar, bottom, top } = windowM;
  const trim = profile ? 'window' : 'casing';
  for (const x of [-windowHalf, windowHalf]) timber(x - frame / 2, x + frame / 2,
    bottom - frame / 2, top + frame / 2, .213, trim, 'y', .005);
  for (const y of [bottom, top]) timber(-windowHalf - frame * .57, windowHalf + frame * .57,
    y - frame / 2, y + frame / 2, .228, trim, 'x', .006);
  timber(-bar / 2, bar / 2, bottom, top, .106, trim, 'y', .003);
  timber(-windowHalf, windowHalf, (bottom + top - bar) / 2,
    (bottom + top + bar) / 2, .106, trim, 'x', .003);
}

export async function build(graphic, lod = 'high', condition = 'aged', { bare = false, hue = '', legacy = false } = {}) {
  const design = await spec;
  const item = design.items[graphic];
  if (!item || !['high', 'low'].includes(lod) || !['new', 'aged'].includes(condition)) throw new Error('无效的构件或版本。');
  const high = lod === 'high';
  const revised = !bare && !legacy;
  const profile = revised && graphic !== '0006' ? await materialProfile(graphic) : null;
  const mats = revised ? await revisedMaterials(graphic, lod, condition, profile) :
    materials(bare ? null : await pbrMaps(lod, condition), condition);
  const buckets = Object.fromEntries(Object.keys(mats).map(key => [key, []]));
  for (const axis of item.bays) makeBay(buckets, axis, item, design, high, profile);
  if (item.post) {
    const [x, z] = item.post.map(side => side * design.tileM / 2);
    const width = design.postWidthM;
    makeTimber(buckets, [width, design.heightM, width], [x, design.heightM / 2, z],
      'casing', 'y', .012, null, high);
  }
  const root = new THREE.Group();
  root.name = `0x${graphic} · ${item.label}`;
  root.userData = { graphic, lod, condition, version: revised ? 'material-v3' : design.version, hue: hue || null,
    tileM: design.tileM, heightZ: design.heightZ, pivotM: [0, 0, 0], bays: item.bays };
  for (const [slot, pieces] of Object.entries(buckets)) {
    if (pieces.length) {
      const mesh = new THREE.Mesh(mergeGeometries(pieces), mats[slot]);
      mesh.name = slot;
      root.add(mesh);
      for (const geometry of pieces) geometry.dispose();
    } else mats[slot].dispose();
  }
  if (!bare && hue) {
    const original = root.children.map(node => node.material);
    applyComponentHue(root, 'wood', hue);
    original.forEach((material, index) => {
      if (root.children[index].material !== material) material.dispose();
    });
  }
  return root;
}

export function release(root) {
  for (const mesh of root.children) {
    mesh.geometry.dispose();
    mesh.material.dispose();
  }
}

export async function exportModel(graphic, lod, condition, hue, legacy = false) {
  const model = await build(graphic, lod, condition, { hue, legacy });
  try {
    return await new GLTFExporter().parseAsync(model, { binary: true });
  } finally {
    release(model);
  }
}
