import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';

export const assetRoot = new URL('../../../art/item/0005-hd-first-v1/', import.meta.url);
async function getProfile() {
  const response = await fetch(new URL('profile.json', assetRoot));
  if (!response.ok) throw new Error('找不到从高清素材提取的轮廓。');
  return response.json();
}

const loader = new THREE.TextureLoader();
let materialPromise;
function getMaterial() {
  materialPromise ??= (async () => {
    const [map, normalMap, orm] = await Promise.all(['albedo', 'normal', 'orm'].map(channel =>
      loader.loadAsync(new URL(`model-textures/0005-${channel}.png`, assetRoot).href)));
    map.colorSpace = THREE.SRGBColorSpace;
    return new THREE.MeshStandardMaterial({
      name: '0005 painted limestone and aged copper',
      map, normalMap, aoMap: orm, metalnessMap: orm, roughnessMap: orm,
      roughness: 1, metalness: 1, aoMapIntensity: .9,
      userData: { uvGroup: 'mineral', source: '0005-albedo.png and aligned HD maps' },
    });
  })().catch(error => {
    materialPromise = undefined;
    throw error;
  });
  return materialPromise;
}

export async function buildHdModel(lod = 'high') {
  const [profile, material] = await Promise.all([getProfile(), getMaterial()]);
  const dims = profile.dimensionsM;
  const front = profile.frontBounds;
  const maxY = front.top + front.height - 1;
  const dx = front.width - 1;
  const dy = front.height - 1;
  const contour = points => points.map(([x, y]) =>
    new THREE.Vector2((x - front.left) / dx * dims.width, (maxY - y) / dy * dims.height));
  const polygons = profile.profiles[lod];
  const shape = new THREE.Shape(contour(polygons.outer));
  for (const hole of polygons.holes) shape.holes.push(new THREE.Path(contour(hole)));

  // Texture coordinates are the inverse of the image-to-profile mapping.
  // The two caps sample the painted face; walls transition toward the authored flank.
  const [textureWidth, textureHeight] = profile.textureSize;
  const uvAt = (vertices, index, side) => {
    const offset = side ? vertices[index * 3 + 2] / dims.depth : 0;
    const u = front.left + vertices[index * 3] / dims.width * dx + offset * profile.sideSamplingOffsetPx[0] + .5;
    const v = maxY - vertices[index * 3 + 1] / dims.height * dy + offset * profile.sideSamplingOffsetPx[1] + .5;
    return new THREE.Vector2(u / textureWidth, 1 - v / textureHeight);
  };
  const uv = {
    generateTopUV(_geom, v, a, b, c) { return [a, b, c].map(i => uvAt(v, i, false)); },
    generateSideWallUV(_geom, v, a, b, c, d) { return [a, b, c, d].map(i => uvAt(v, i, true)); },
  };
  const geometry = new THREE.ExtrudeGeometry(shape, { depth: dims.depth, bevelEnabled: false, UVGenerator: uv });
  geometry.translate(0, 0, -dims.depth / 2);
  geometry.clearGroups();
  const root = new THREE.Group();
  root.name = '0x0005 · HD-first study';
  root.rotation.y = THREE.MathUtils.degToRad(profile.placement.yawDeg);
  root.userData = { graphic: '0005', lod, stage: profile.stage, sourceGeneration: profile.sourceGeneration,
    hdInputHashes: profile.hdInputHashes, textureHashes: profile.textureHashes };
  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = 'Extrusion of the HD face mask';
  root.add(mesh);
  return root;
}

export async function exportHdModel(lod) {
  const model = await buildHdModel(lod);
  try {
    return await new GLTFExporter().parseAsync(model, { binary: true });
  } finally {
    model.traverse(node => { if (node.isMesh) node.geometry.dispose(); });
  }
}
