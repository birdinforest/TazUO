import * as THREE from 'three';

const xAxis = new THREE.Vector3(1, 0, 0);
const yAxis = new THREE.Vector3(0, 1, 0);
const zAxis = new THREE.Vector3(0, 0, 1);

function mineralAxes(normal) {
  const x = Math.abs(normal.x), y = Math.abs(normal.y), z = Math.abs(normal.z);
  if (y >= x && y >= z) return [xAxis, zAxis];
  return x > z ? [zAxis, yAxis] : [xAxis, yAxis];
}

function hash(seed) {
  const n = Math.sin(seed) * 43758.5453;
  return n - Math.floor(n);
}

export function applyPbrUVs(geometry, mesh) {
  const kind = mesh.material.userData.uvGroup;
  const uv = geometry.getAttribute('uv');
  const origin = new THREE.Vector3().setFromMatrixPosition(mesh.matrixWorld);
  const uOffset = hash(origin.x * 2.781 + origin.y * 41.34 + origin.z * 7.183);
  if (kind === 'shingle') {
    // Offset the grain across the board; the eave lip stays at the authored v.
    for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) + uOffset);
    return;
  }
  if (kind !== 'wood' && kind !== 'mineral') return;
  const positions = geometry.getAttribute('position');
  const normals = geometry.getAttribute('normal');
  const normal = new THREE.Vector3();
  const position = new THREE.Vector3();
  const vertexNormal = new THREE.Vector3();
  const axes = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  mesh.matrixWorld.extractBasis(...axes);
  axes.sort((a, b) => b.lengthSq() - a.lengthSq());
  axes.forEach(axis => axis.normalize());
  const vOffset = hash(origin.x * 27.2 + origin.y * 3.13 + origin.z * 14.2);

  // Texture dimensions come from world units. Individual rails keep grain along their length.
  for (let start = 0; start < positions.count; start += 3) {
    normal.set(0, 0, 0);
    for (let i = start; i < start + 3; i++) normal.add(vertexNormal.fromBufferAttribute(normals, i));
    normal.normalize();
    let u, v, uScale, vScale;
    if (kind === 'wood') {
      const [long, across, thickness] = axes;
      const cap = Math.abs(normal.dot(long)) > .84;
      u = cap || Math.abs(normal.dot(across)) < Math.abs(normal.dot(thickness)) ? across : thickness;
      v = cap ? thickness : long;
      const [width, length] = mesh.material.userData.uvSize ?? [.34, 1.37];
      uScale = width;
      vScale = cap ? width : length;
    } else {
      [u, v] = mineralAxes(normal);
      [uScale, vScale] = mesh.material.userData.uvSize ?? [.86, 1.29];
    }
    for (let i = start; i < start + 3; i++) {
      position.fromBufferAttribute(positions, i);
      if (kind === 'wood') {
        position.sub(origin);
        uv.setXY(i, position.dot(u) / uScale + uOffset, position.dot(v) / vScale + vOffset);
      } else {
        uv.setXY(i, position.dot(u) / uScale, position.dot(v) / vScale);
      }
    }
  }
}
