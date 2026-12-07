import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { buildAnkhGeometry } from './ankh-geometry.mjs';

const specUrl = new URL('./spec.json', import.meta.url);
export const spec = await fetch(specUrl).then(response => {
  if (!response.ok) throw new Error(`Item specification HTTP ${response.status}`);
  return response.json();
});
const textureRoot = new URL(`../../../art/item/${spec.assetVersion}/textures/`, import.meta.url);
const textures = new Map();
const loader = new THREE.TextureLoader();

function texture(lod, family, condition, channel) {
  const key = `${lod}/${family}-${condition}-${channel}.png`;
  if (!textures.has(key)) {
    textures.set(key, loader.loadAsync(new URL(key, textureRoot).href).then(map => {
      map.name = key;
      map.wrapS = map.wrapT = THREE.RepeatWrapping;
      if (channel === 'albedo') map.colorSpace = THREE.SRGBColorSpace;
      return map;
    }).catch(error => {
      textures.delete(key);
      throw new Error(`Unable to load ${key}: ${error.message ?? 'image unavailable'}`);
    }));
  }
  return textures.get(key);
}

async function surface(lod, family, condition) {
  const [map, normalMap, orm] = await Promise.all(['albedo', 'normal', 'orm'].map(channel =>
    texture(lod, family, condition, channel)));
  return new THREE.MeshStandardMaterial({
    name: `${family}-${condition}-${lod}`, map, normalMap, roughnessMap: orm, metalnessMap: orm, aoMap: orm,
    roughness: 1, metalness: 1, aoMapIntensity: .9, userData: { uvGroup: family === 'stone' ? 'mineral' : null,
      wear: family === 'bronze' ? 'metal' : null },
  });
}

export async function buildItem(graphic, lod, condition, { family = '', color = '', showMarker = false } = {}) {
  const item = spec.items[graphic], quality = spec.lod[lod];
  if (!item || !quality || !['new', 'aged'].includes(condition)) throw new Error('Unknown item variant');
  const root = new THREE.Group();
  root.name = `0x${graphic} ${item.label}`;
  root.userData = { graphic, lod, condition, backend: 'threejs', markerOnly: item.kind === 'marker',
    ...(color && family ? { hue: { family, color } } : {}) };
  if (item.kind === 'marker') {
    const material = new THREE.MeshBasicMaterial({
      name: showMarker ? 'Editor marker only' : 'Invisible runtime marker',
      color: '#d3a04d', opacity: showMarker ? .6 : 0, transparent: true, depthWrite: false,
    });
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(item.markerWidth, .008, item.markerWidth), material);
    mesh.position.y = .004;
    root.add(mesh);
    return root;
  }
  const [stone, bronze] = await Promise.all([surface(lod, 'stone', condition), surface(lod, 'bronze', condition)]);
  buildAnkhGeometry(root, item, quality, spec.ankh, { stone, bronze }, lod === 'high');
  if (family && color) applyComponentHue(root, family, color);
  return root;
}

export async function exportItem(graphic, lod, condition, hue) {
  const model = await buildItem(graphic, lod, condition, hue);
  try {
    return await new GLTFExporter().parseAsync(model, { binary: true, maxTextureSize: spec.lod[lod].texturePx });
  } finally {
    disposeItem(model);
  }
}

export function disposeItem(model) {
  if (!model) return;
  const materials = new Set();
  model.traverse(node => {
    if (!node.isMesh) return;
    node.geometry.dispose();
    materials.add(node.material);
  });
  for (const material of materials) material.dispose();
}
