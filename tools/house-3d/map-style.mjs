import * as THREE from 'three';
import { loadMaterials } from './components.mjs';

const keys = ['plaster', 'oak', 'floor', 'stone', 'quoin', 'stair', 'stair-hue', 'south', 'north', 'glass'];

export async function loadMapMaterials(anisotropy) {
  const loader = new THREE.TextureLoader();
  async function load(key, role) {
    const file = `${key}-${role}.png`;
    const texture = await loader.loadAsync(`./assets/map-building/style/${file}`);
    texture.name = file;
    texture.anisotropy = Math.min(anisotropy, 8);
    if (role === 'color') texture.colorSpace = THREE.SRGBColorSpace;
    return texture;
  }

  const [materials, maps] = await Promise.all([
    loadMaterials(anisotropy),
    Promise.all(keys.map(async key => {
      const [color, normal] = await Promise.all([
        load(key, 'color'),
        key === 'glass' ? null : load(key, 'normal'),
      ]);
      return { key, color, normal };
    })),
  ]);
  for (const key of ['quoin', 'stair', 'stair-hue']) {
    materials[key] = materials.stone.clone();
    materials[key].name = `Skara ${key}`;
  }
  for (const { key, color, normal } of maps) {
    for (const material of materials[`${key}Tones`] ?? [materials[key]]) {
      material.map = color;
      if (normal) material.normalMap = normal;
    }
  }
  // The original panes carry pale blue glints even in shaded elevations.
  const glass = materials.glass;
  glass.opacity = .82;
  glass.emissive.set('#b7e9f0');
  glass.emissiveMap = glass.map;
  glass.emissiveIntensity = .57;
  return materials;
}
