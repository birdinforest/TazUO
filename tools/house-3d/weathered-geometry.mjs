import * as THREE from 'three';

const clamp = THREE.MathUtils.clamp;
const smooth = THREE.MathUtils.smoothstep;

function field(x, y, z) {
  return Math.sin(x * 1.27 + y * .74 - z * 1.63) * Math.cos(z * 1.42 + y * 1.19)
    + .40 * Math.sin(x * 2.84 - z * 2.53 + y * 3.19)
    + .21 * Math.cos(x * 6.39 + y * 3.24 + z * 6.29);
}

function wearProfile(node) {
  const { name, material } = node;
  const { uvGroup, wear } = material.userData;
  if (uvGroup === 'shingle') return 'tile';
  if (uvGroup === 'wood') return name.includes('floor plank') || name.includes('long wood plank') ? 'floor' : 'oak';
  if (uvGroup === 'mineral') {
    if (name.includes('tread')) return 'tread';
    if (material.name.includes('plaster') || material.name.includes('in casing')) return 'plaster';
    return 'stone';
  }
  return wear;
}

// The profiles use world lengths so a pillar, thin book cover and long plank
// don't acquire the same bevel radius when their model scales differ.
const profiles = {
  plaster: [.022, .038, .53],
  stone: [.026, .054, .37],
  tread: [.031, .043, .30],
  oak: [.014, .021, .47],
  floor: [.004, .009, .47],
  tile: [.009, .013, .40],
  metal: [.005, .011, .16],
  cloth: [.015, .013, .18],
  paper: [.004, .005, .14],
  clay: [.009, .016, .16],
  glass: [.003, .0015, .17],
};

const local = new THREE.Vector3();
const dimensions = new THREE.Vector3();
const rounded = new THREE.Vector3();
const delta = new THREE.Vector3();
const world = new THREE.Vector3();
const normal = new THREE.Vector3();
const inverse = new THREE.Matrix4();
const normalMatrix = new THREE.Matrix3();
const localNormal = new THREE.Vector3();
const edgeA = new THREE.Vector3();
const edgeB = new THREE.Vector3();
const faceNormal = new THREE.Vector3();

function blockSurface(node, radius, spacing) {
  dimensions.setFromMatrixScale(node.matrixWorld);
  const counts = dimensions.toArray().map(d => clamp(Math.ceil(d / spacing) + 2, 3, 13));
  const grid = new THREE.BoxGeometry(1, 1, 1, ...counts);
  const p = grid.attributes.position;
  const n = grid.attributes.normal;
  // Keep narrow bands near the arrises and space the remaining face vertices across its full width.
  function rim(value, length, segments, bevel) {
    if (Math.abs(value) > .499999) return Math.sign(value) * length * .5;
    const fraction = (value + .5) * segments - 1;
    return (fraction / (segments - 2) - .5) * Math.max(0, length - bevel * 2);
  }
  const bevel = Math.min(radius, Math.min(...dimensions.toArray()) * .27);
  for (let i = 0; i < p.count; i++) {
    local.fromBufferAttribute(p, i);
    rounded.set(rim(local.x, dimensions.x, counts[0], bevel), rim(local.y, dimensions.y, counts[1], bevel),
      rim(local.z, dimensions.z, counts[2], bevel));
    normal.fromBufferAttribute(n, i);
    // Relieve the arris at different depths without opening seams between the six faces.
    world.copy(local).applyMatrix4(node.matrixWorld);
    const amount = bevel * (.78 + clamp(field(world.x * 6, world.y * 6, world.z * 6), -1, 1) * .18);
    delta.set(
      clamp(rounded.x, -dimensions.x / 2 + amount, dimensions.x / 2 - amount),
      clamp(rounded.y, -dimensions.y / 2 + amount, dimensions.y / 2 - amount),
      clamp(rounded.z, -dimensions.z / 2 + amount, dimensions.z / 2 - amount));
    rounded.sub(delta);
    if (rounded.lengthSq() > 1e-12) normal.copy(rounded).normalize();
    rounded.copy(delta).addScaledVector(normal, amount).divide(dimensions);
    p.setXYZ(i, rounded.x, rounded.y, rounded.z);
    // Compensate for the length scaling when transformed to world space.
    normal.multiply(dimensions).normalize();
    n.setXYZ(i, normal.x, normal.y, normal.z);
  }
  const triangles = grid.toNonIndexed();
  grid.dispose();
  return triangles.applyMatrix4(node.matrixWorld);
}

function splitTriangles(geometry, passes) {
  // Split all three edges in lockstep so displaced neighbouring faces still share their vertices.
  const order = [0, 3, 5, 3, 1, 4, 5, 4, 2, 3, 4, 5];
  for (let pass = 0; pass < passes; pass++) {
    for (const name of ['position', 'normal', 'uv']) {
      const { array, itemSize } = geometry.attributes[name];
      const expanded = new Float32Array(array.length * 4);
      const ring = new Float32Array(6 * itemSize);
      for (let base = 0; base < array.length; base += 3 * itemSize) {
        ring.set(array.subarray(base, base + 3 * itemSize));
        for (let edge = 0; edge < 3; edge++) {
          for (let c = 0; c < itemSize; c++) {
            ring[(3 + edge) * itemSize + c] =
              .5 * (ring[edge * itemSize + c] + ring[((edge + 1) % 3) * itemSize + c]);
          }
        }
        for (let v = 0; v < order.length; v++) {
          const start = order[v] * itemSize;
          expanded.set(ring.subarray(start, start + itemSize), base * 4 + v * itemSize);
        }
      }
      geometry.setAttribute(name, new THREE.BufferAttribute(expanded, itemSize));
    }
  }
}

export function weatherSurface(geometry, node) {
  if (node.userData.flushWall) {
    const colors = new Float32Array(geometry.attributes.position.count * 3).fill(1);
    geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    node.material.vertexColors = true;
    return;
  }
  const family = wearProfile(node);
  const treatment = profiles[family];
  if (!treatment) return;
  const [radius, relief, spacing] = treatment;
  const { wornFrame, wornFurniture } = node.userData;
  const wornEdge = wornFrame || wornFurniture;
  const entranceTread = node.userData.entranceTread;
  const isBlock = node.geometry.type === 'BoxGeometry' || node.geometry.type === 'RoundedBoxGeometry';
  let sculpted = geometry;
  if (isBlock) {
    sculpted = blockSurface(node, entranceTread ? .037 : wornEdge ? .022 : radius, entranceTread ? .135 : wornEdge ? .23 : spacing);
  } else if (family === 'plaster' || family === 'stone') {
    splitTriangles(geometry, family === 'plaster' ? 2 : 1);
  }
  if (sculpted !== geometry) {
    for (const name of ['position', 'normal', 'uv']) geometry.setAttribute(name, sculpted.attributes[name]);
    sculpted.dispose();
  }
  const p = geometry.attributes.position;
  const n = geometry.attributes.normal;
  const color = new Float32Array(p.count * 3);
  const bounded = isBlock && node.scale.x > 0 && node.scale.y > 0 && node.scale.z > 0;
  const wall = family === 'plaster';
  if (wall && !node.geometry.boundingBox) node.geometry.computeBoundingBox();
  const limits = node.geometry.boundingBox;
  const stairFace = node.material.userData.interiorTread || entranceTread;
  if (wornEdge) dimensions.setFromMatrixScale(node.matrixWorld);
  inverse.copy(node.matrixWorld).invert();
  normalMatrix.getNormalMatrix(inverse);
  for (let i = 0; i < p.count; i++) {
    world.fromBufferAttribute(p, i);
    local.copy(world).applyMatrix4(inverse);
    normal.fromBufferAttribute(n, i).normalize();
    const grain = field(world.x * 4.1, world.y * 4.1, world.z * 4.1);
    const fine = field(world.x * 11, world.y * 11, world.z * 11);
    const vertical = wall ? Math.abs(localNormal.copy(normal).applyMatrix3(normalMatrix).normalize().y) : 0;
    // Keep deck and tread tops level while the aged nosing and risers take deeper chips.
    const levelTop = family === 'tread' || family === 'floor';
    const heightFactor = levelTop && normal.y > .85 ? .16 : 1;
    const chipped = Math.max(0, grain - .28);
    const offset = relief * heightFactor * (.18 * fine - (entranceTread ? .81 : .56) * chipped);
    if (isBlock) {
      world.addScaledVector(normal, offset);
    } else {
      // Welded borders on separately shaded faces use the same displacement.
      world.set(world.x + relief * fine * .26, world.y + offset * .63, world.z + relief * grain * .32);
    }
    p.setXYZ(i, world.x, world.y, world.z);

    const arris = bounded && Math.max(Math.abs(local.x * local.y), Math.abs(local.y * local.z),
      Math.abs(local.x * local.z)) > .19 ? 1 : 0;
    const risingDamp = wall && vertical < .35 ? field(world.x * 1.8, 0, world.z * 1.8) : 0;
    const grime = wall && vertical < .35
      ? (1 - smooth(local.y, limits.min.y, THREE.MathUtils.lerp(limits.min.y, limits.max.y, .22 + .06 * risingDamp)))
        * (.058 + .031 * risingDamp)
      : 0;
    const rub = (family === 'oak' || levelTop || family === 'metal') ? .065 * arris * Math.max(0, 1 - chipped) : 0;
    const faceShade = family === 'floor' ? .34 * (1 - smooth(normal.y, .30, .92))
      : stairFace ? .32 * (1 - smooth(normal.y, .20, .86)) : 0;
    const mottling = wall ? .026 : family === 'floor' ? .035 : .066;
    const shade = clamp(.91 + grain * mottling + fine * (wall ? .013 : .025) - grime + rub - faceShade, .45, 1);
    if (wornEdge && bounded) {
      // Two nearby faces define an arris. The timber face between them retains its darker finish.
      const x = (.5 - Math.abs(local.x)) * dimensions.x;
      const y = (.5 - Math.abs(local.y)) * dimensions.y;
      const z = (.5 - Math.abs(local.z)) * dimensions.z;
      const edge = x + y + z - Math.min(x, y, z) - Math.max(x, y, z);
      const wear = (1 - smooth(edge, .005, .026)) * clamp(.72 + grain * .32, .22, 1);
      if (wornFurniture) {
        const face = (.83 + wear * .17) * shade;
        color.set([face, face * (1 - wear * .035), face * (1 - wear * .09)], i * 3);
      } else {
        color.set([shade * (.69 + wear * .31), shade * (.67 + wear * .28), shade * (.66 + wear * .22)], i * 3);
      }
    } else {
      color.set([shade, shade * (1 - grime * .08), shade * (1 - grime * .16)], i * 3);
    }
  }
  for (let start = 0; start < p.count; start += 3) {
    world.fromBufferAttribute(p, start);
    edgeA.fromBufferAttribute(p, start + 1).sub(world);
    edgeB.fromBufferAttribute(p, start + 2).sub(world);
    faceNormal.crossVectors(edgeA, edgeB).normalize();
    for (let i = start; i < start + 3; i++) {
      normal.fromBufferAttribute(n, i);
      const orientation = Math.sign(normal.dot(faceNormal));
      normal.multiplyScalar(.72).addScaledVector(faceNormal, orientation * .28).normalize();
      n.setXYZ(i, normal.x, normal.y, normal.z);
    }
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(color, 3));
  node.material.vertexColors = true;
}
