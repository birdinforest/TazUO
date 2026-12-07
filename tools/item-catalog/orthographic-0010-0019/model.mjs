import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';

export const output = new URL('../../../art/item/0010-0019-orthographic-v2/', import.meta.url);
export const spec = fetch(new URL('design.json', import.meta.url)).then(response => {
  if (!response.ok) throw new Error('无法读取木墙设计参数。');
  return response.json();
});
const loader = new THREE.TextureLoader();
const cache = new Map();
const labels = { boards: 'Oak · individual planks', casing: 'Oak · hewn post', endgrain: 'Oak · exposed cut ends' };

function maps(graphic, lod, condition, role) {
  const stem = `textures/${graphic}/${lod}/${role}-${condition}`;
  if (!cache.has(stem)) {
    cache.set(stem, Promise.all(['albedo', 'normal', 'orm'].map(channel =>
      loader.loadAsync(new URL(`${stem}-${channel}.png`, output).href))).then(([map, normalMap, orm]) => {
      map.colorSpace = THREE.SRGBColorSpace;
      for (const texture of [map, normalMap, orm]) texture.anisotropy = 8;
      return { map, normalMap, aoMap: orm, roughnessMap: orm, metalnessMap: orm };
    }).catch(error => {
      cache.delete(stem);
      throw error;
    }));
  }
  return cache.get(stem);
}

async function finish(graphic, role, lod, condition, bare) {
  if (role === 'backing') {
    return new THREE.MeshStandardMaterial({
      name: 'Recessed seams', color: bare ? '#5e5448' : condition === 'aged' ? '#2c211a' : '#422f23', roughness: .95,
    });
  }
  const textures = bare ? null : await maps(graphic, lod, condition, role);
  const relief = condition === 'aged' ? .71 : .50;
  return new THREE.MeshStandardMaterial({
    name: labels[role], color: bare ? role === 'endgrain' ? '#c3b39a' : '#a99a81' : '#ffffff',
    ...textures, roughness: textures ? 1 : .88, metalness: textures ? 1 : 0,
    normalScale: new THREE.Vector2(relief, relief),
    userData: { uvGroup: 'wood', hueChannel: 'baseColor', condition },
  });
}

const newParts = () => ({ position: [], normal: [], uv: [] });

function addTimber(parts, dimensions, offset, role, axis, half, radius, band = 0) {
  const [width, height, depth] = dimensions;
  const geometry = radius > 0 ? new RoundedBoxGeometry(width, height, depth, 1, radius) :
    new THREE.BoxGeometry(width, height, depth).toNonIndexed();
  const { position, normal } = geometry.attributes;
  const p = new THREE.Vector3(), n = new THREE.Vector3();
  let endFace = false;
  for (let i = 0; i < position.count; i++) {
    if (i % 3 === 0) {
      const up = Math.abs(normal.getY(i) + normal.getY(i + 1) + normal.getY(i + 2));
      endFace = role !== 'backing' && up > 2.29;
    }
    p.fromBufferAttribute(position, i);
    n.fromBufferAttribute(normal, i);
    const [x, y, z] = p;
    const count = role === 'boards' && !endFace ? 6 : 1;
    const section = parts[endFace ? 'endgrain' : role];
    const across = endFace ? x / width : Math.abs(n.x) > Math.abs(n.z) ? z / depth : x / width;
    const along = endFace ? z / depth : y / height;
    section.uv.push(((endFace ? 0 : band) + .5 + across * .94) / count, .5 + along * .952);
    p.x += offset[0];
    p.y += offset[1];
    p.z += offset[2];
    if (axis === 'z') {
      p.set(half - p.z, p.y, p.x);
      n.set(-n.z, n.y, n.x);
    } else if (axis === 'x') p.z += half;
    section.position.push(...p);
    section.normal.push(...n);
  }
  geometry.dispose();
}

export async function build(graphic, lod = 'high', condition = 'aged', { bare = false, hue = '' } = {}) {
  const book = await spec;
  const item = book.items[graphic];
  if (!item || !['high', 'low'].includes(lod) || !['aged', 'new'].includes(condition)) {
    throw new Error('无效的 Graphic 或版本。');
  }
  const high = lod === 'high';
  const half = book.tileM / 2;
  const parts = Object.fromEntries(['boards', 'casing', 'endgrain', 'backing'].map(role => [role, newParts()]));
  for (const axis of item.axes) {
    const start = -half, end = half - (item.post ? item.postM / 2 : 0);
    const span = end - start;
    const heights = [1, .991, .994, .988, .996, .990];
    for (let index = 0; index < item.order.length; index++) {
      const min = start + span * item.edges[index];
      const seam = index + 1 === item.order.length ? 0 : .004;
      const max = start + span * item.edges[index + 1] - seam;
      const height = item.heightM * heights[(index + (axis === 'z' && item.post ? 2 : 0)) % heights.length];
      const depth = item.depthM * [1, .94, .98, .92, .96, .94][index];
      const band = item.order[(index + (axis === 'z' && item.post ? 1 : 0)) % item.order.length];
      addTimber(parts, [max - min, height, depth], [(min + max) / 2, height / 2, 0],
        'boards', axis, half, high ? .0034 : 0, band);
    }
    const coreHeight = item.heightM - .023;
    addTimber(parts, [span - .0007, coreHeight, item.depthM * .71], [(end + start) / 2, coreHeight / 2 + .002, 0],
      'backing', axis, half, 0);
  }
  if (item.post) addTimber(parts, [item.postM, item.heightM, item.postM], [half, item.heightM / 2, half],
    'casing', null, half, high ? .0045 : 0);
  const meshes = await Promise.all(Object.entries(parts).filter(([, buffers]) => buffers.position.length)
    .map(async ([role, buffers]) => {
      const material = await finish(graphic, role, lod, condition, bare);
      const geometry = new THREE.BufferGeometry();
      for (const [attribute, data] of Object.entries(buffers)) {
        geometry.setAttribute(attribute, new THREE.Float32BufferAttribute(data, attribute === 'uv' ? 2 : 3));
      }
      const mesh = new THREE.Mesh(geometry, material);
      mesh.name = role;
      return mesh;
    }));
  const model = new THREE.Group();
  model.name = `0x${graphic} · ${item.label}`;
  model.add(...meshes);
  model.userData = { graphic, version: book.version, lod, condition, hue: hue || null, pivotM: [0, 0, 0],
    heightZ: item.heightZ, collisionHeightM: item.heightZ * book.zUnitM, visibleHeightM: item.heightM,
    axes: item.axes, tileM: book.tileM };
  if (!bare && hue) {
    const original = meshes.map(mesh => mesh.material);
    applyComponentHue(model, 'wood', hue);
    original.forEach((material, i) => {
      if (meshes[i].material !== material) material.dispose();
    });
  }
  return model;
}

export function release(model) {
  for (const mesh of model.children) {
    mesh.geometry.dispose();
    mesh.material.dispose();
  }
}

export async function exportModel(graphic, lod, condition, hue) {
  const model = await build(graphic, lod, condition, { hue });
  try {
    return await new GLTFExporter().parseAsync(model, { binary: true });
  } finally {
    release(model);
  }
}
