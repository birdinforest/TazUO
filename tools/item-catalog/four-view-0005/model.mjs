import * as THREE from 'three';
import { MarchingCubes } from 'three/addons/objects/MarchingCubes.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';

export const assetRoot = new URL('../../../art/item/0005-four-view-v1/', import.meta.url);
const textureRoot = new URL('../first-five-v1/textures/', assetRoot);
const loader = new THREE.TextureLoader();
const textures = new Map();

async function checked(url, format) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url.pathname} · HTTP ${response.status}`);
  return response[format]();
}

function maps(family, lod) {
  const key = `${family}/${lod}`;
  if (!textures.has(key)) {
    const loads = ['albedo', 'normal', 'orm'].map(channel =>
      loader.loadAsync(new URL(`${lod}/${family}-aged-${channel}.png`, textureRoot).href));
    textures.set(key, Promise.all(loads).then(([map, normalMap, orm]) => {
      map.colorSpace = THREE.SRGBColorSpace;
      for (const sampler of [map, normalMap, orm]) sampler.wrapS = sampler.wrapT = THREE.RepeatWrapping;
      return new THREE.MeshStandardMaterial({
        name: family === 'stone' ? 'Four-view dressed stone' : 'Four-view aged bronze band',
        color: new THREE.Color(family === 'stone' ? '#c2c6bb' : '#f6e3ce'),
        map, normalMap, aoMap: orm, roughnessMap: orm, metalnessMap: orm,
        aoMapIntensity: .78, roughness: 1, metalness: 1,
      });
    }).catch(error => {
      textures.delete(key);
      throw error;
    }));
  }
  return textures.get(key);
}

function surfaceCoordinates(array, candidate) {
  const [p, q] = candidate.bounds;
  const center = new THREE.Vector3(...p).lerp(new THREE.Vector3(...q), .5);
  const extent = new THREE.Vector3(...q).sub(new THREE.Vector3(...p)).multiplyScalar(.5);
  const origin = new THREE.Vector3().fromArray(array);
  const geometry = new THREE.BufferGeometry();
  const n = array.length / 3;
  if (n < 48) throw new Error('四视图相交没有生成有效表面。');
  geometry.setAttribute('position', new THREE.BufferAttribute(array, 3));
  geometry.scale(...extent.toArray());
  geometry.translate(...center.toArray());
  const position = geometry.attributes.position;
  for (let i = 0; i < position.count; i++) {
    origin.fromBufferAttribute(position, i);
    if (origin.x < .0018) origin.x = 0;
    if (origin.y < .0018) origin.y = 0;
    position.setXYZ(i, origin.x, origin.y, origin.z);
  }
  return { geometry, extent };
}

function assignSurfaces(geometry, normals) {
  const position = geometry.attributes.position;
  const groups = [{ position: [], normal: [], uv: [] }, { position: [], normal: [], uv: [] }];
  const mean = new THREE.Vector3();
  const point = new THREE.Vector3();
  const normal = new THREE.Vector3();
  for (let i = 0; i < position.count; i += 3) {
    mean.set(0, 0, 0);
    for (let v = i; v < i + 3; v++) mean.add(point.fromBufferAttribute(position, v));
    mean.divideScalar(3);
    const bronze = mean.x < .18 && mean.y > .742 && mean.y < .808;
    const section = groups[Number(bronze)];
    normal.set(normals[i * 3], normals[i * 3 + 1], normals[i * 3 + 2]);
    const endGrain = Math.abs(normal.y) > .57;
    const face = Math.abs(normal.z) > Math.abs(normal.x);
    for (let v = i; v < i + 3; v++) {
      point.fromBufferAttribute(position, v);
      section.position.push(point.x, point.y, point.z);
      section.normal.push(normals[v * 3], normals[v * 3 + 1], normals[v * 3 + 2]);
      section.uv.push((face || endGrain ? point.x : point.z) / .63,
        (endGrain ? point.z : point.y) / .63);
    }
  }
  const result = new THREE.BufferGeometry();
  let index = 0;
  for (const [slot, section] of groups.entries()) {
    const count = section.position.length / 3;
    if (count) result.addGroup(index, count, slot);
    index += count;
  }
  for (const key of ['position', 'normal', 'uv']) {
    result.setAttribute(key, new THREE.Float32BufferAttribute(groups.flatMap(group => group[key]), key === 'uv' ? 2 : 3));
  }
  result.computeBoundingBox();
  return result;
}

export async function buildModel(lod = 'high') {
  const drawings = await checked(new URL("orthographic.json", assetRoot), "json");
  if (drawings.state !== "orthographic-inputs") throw new Error("这套四视图已被修订正视图取代。");
  const candidate = await checked(new URL('volume.json', assetRoot), 'json');
  const record = candidate.grids[lod];
  if (!record) throw new Error('没有这个细节级别。');
  const [buffer, stone, bronze] = await Promise.all([
    checked(new URL(record.file, assetRoot), 'arrayBuffer'), maps('stone', lod), maps('bronze', lod),
  ]);
  const field = new Float32Array(buffer);
  if (field.length !== record.resolution ** 3) throw new Error('四视图体积数据长度不正确。');
  // Shader inputs are separate from the scalar hull. Neither the discarded mesh nor its maps are read.
  const iso = new MarchingCubes(record.resolution, stone, false, false, 100000);
  iso.field.set(field);
  iso.isolation = 0;
  iso.update();
  if (iso.count > 299997) throw new Error('网格超过本次重建的三角面上限。');
  const n = iso.count * 3;
  const { geometry, extent } = surfaceCoordinates(iso.geometry.attributes.position.array.slice(0, n), candidate);
  const raw = iso.geometry.attributes.normal.array;
  const normals = new Float32Array(n);
  const normal = new THREE.Vector3();
  for (let i = 0; i < n; i += 3) {
    normal.set(raw[i] / extent.x, raw[i + 1] / extent.y, raw[i + 2] / extent.z).normalize();
    normal.toArray(normals, i);
  }
  const mesh = new THREE.Mesh(assignSurfaces(geometry, normals), [stone, bronze]);
  mesh.name = 'Surface intersected from front, side, top and bottom silhouettes';
  geometry.dispose();
  iso.geometry.dispose();
  const root = new THREE.Group();
  root.name = '0x0005 · four-view candidate';
  root.rotation.y = THREE.MathUtils.degToRad(candidate.yawDeg);
  root.userData = { graphic: '0005', lod, method: candidate.method,
    volumeSha256: record.sha256, drawingSha256: candidate.sourceSha256, maskHashes: candidate.maskHashes };
  root.add(mesh);
  return root;
}

export async function exportModel(lod) {
  const model = await buildModel(lod);
  try {
    const maxTextureSize = lod === 'high' ? 1024 : 256;
    return await new GLTFExporter().parseAsync(model, { binary: true, maxTextureSize });
  } finally {
    model.children[0].geometry.dispose();
  }
}
