import * as THREE from '../../house-3d/node_modules/three/build/three.module.js';
import { block, group, bayWidth, wallHeight } from '../../house-3d/components.mjs';
import { mergeGeometries } from '../../house-3d/node_modules/three/examples/jsm/utils/BufferGeometryUtils.js';
import { buildAnkhGeometry } from '../first-five/ankh-geometry.mjs';

const half = bayWidth / 2;
const zUnit = wallHeight / 20;
const palette = {
  wood: '#ffffff', stone: '#ffffff', brick: '#ffffff', bronze: '#ffffff',
  relief: '#ebe0cb', mortar: '#706a59', iron: '#51483d', glass: '#8dafab',
};

function materials(family, lod, condition, seed) {
  const result = {};
  for (const [key, color] of Object.entries(palette)) {
    const pbrKey = key === 'relief' || key === 'mortar' ? family : key;
    const variation = key === family && seed !== null ? .90 + (seed % 9) * .012 : 1;
    const material = new THREE.MeshStandardMaterial({
      name: `${key}-${lod}-${condition}`,
      color: new THREE.Color(color).multiplyScalar(variation),
      roughness: key === 'glass' ? .37 : .85, metalness: key === 'iron' ? .64 : 0,
      transparent: key === 'glass', opacity: key === 'glass' ? .48 : 1,
      ...(key === 'glass' ? { side: THREE.DoubleSide, depthWrite: false } : {}),
      userData: {
        ...(key === 'iron' || key === 'glass' ? {} : { pbrKey }),
        ...(pbrKey === 'wood' ? { uvGroup: 'wood' } : {}),
        ...(['stone', 'brick'].includes(pbrKey) ? { uvGroup: 'mineral' } : {}),
        ...(key === 'iron' || key === 'bronze' ? { wear: 'metal' } : {}),
        ...(key === 'glass' ? { uvGroup: 'authored' } : {}),
      },
    });
    result[key] = material;
  }
  return result;
}

function side(root, axis) {
  const frame = group(root, `${axis}-aligned bay`, axis === 'x' ? [0, 0, half] : [half, 0, 0]);
  frame.rotation.y = axis === 'y' ? Math.PI / 2 : 0;
  return frame;
}

function section(frame, name, height, width, depth, material, holes = []) {
  const outline = new THREE.Shape([
    new THREE.Vector2(-width / 2, 0), new THREE.Vector2(width / 2, 0),
    new THREE.Vector2(width / 2, height), new THREE.Vector2(-width / 2, height),
  ]);
  outline.holes.push(...holes.map(points => new THREE.Path(points)));
  const geometry = new THREE.ExtrudeGeometry(outline, { depth, bevelEnabled: false });
  geometry.translate(0, 0, -depth / 2);
  frame.add(Object.assign(new THREE.Mesh(geometry, material), { name }));
}

function punchedOpening(profile, segments) {
  const { x, w, y, top, rise } = profile;
  const vectors = [new THREE.Vector2(x - w / 2, y), new THREE.Vector2(x + w / 2, y)];
  if (rise) {
    for (let n = 0; n <= segments; n++) {
      const angle = Math.PI * n / segments;
      vectors.push(new THREE.Vector2(x + Math.cos(angle) * w / 2, top - rise + Math.sin(angle) * rise));
    }
  } else {
    vectors.push(new THREE.Vector2(x + w / 2, top), new THREE.Vector2(x - w / 2, top));
  }
  return vectors;
}

function woodWall(frame, height, role, high, m, seed) {
  const wood = m.wood;
  const depth = .174;
  const window = role === 'window';
  const windowProfile = { x: 0, w: .574, y: height * .39, top: height * .75, rise: 0 };
  const openings = window ? [punchedOpening(windowProfile, 1)] : [];
  section(frame, 'Solid plank wall core', height, bayWidth, depth, wood, openings);
  const rows = high ? 8 : 4;
  const w = bayWidth / rows;
  for (let i = 0; i < rows; i++) {
    const x = (i + .5) * w - half;
    const board = m[(i + seed) % 4 === 0 ? 'relief' : 'wood'];
    const run = window && Math.abs(x) - w / 2 < windowProfile.w / 2
      ? [[0, windowProfile.y], [windowProfile.top, height]] : [[0, height]];
    for (const [base, top] of run) {
      block(frame, 'Vertical dressed board', [w - .013, top - base, .204],
        [x, (top + base) / 2, 0], board, high);
    }
  }
  const rail = Math.min(.124, height * .18);
  for (const y of [rail * .53, height - rail * .53]) {
    block(frame, 'End rail', [bayWidth, rail, .231], [0, y, 0], m.relief, false);
    if (high && height > .6) {
      for (const x of [-.46, -.24, 0, .24, .46]) for (const sign of [-1, 1]) {
        block(frame, 'Recessed forged fastening', [.025, .025, .016], [x, y, sign * .116], m.iron, true);
      }
    }
  }
  if (role.includes('stud')) {
    const dir = role === 'leading-stud' ? -1 : 1;
    const width = seed % 2 ? .15 : .195;
    block(frame, 'Doubled edge timber', [width, height, .257], [dir * (half - width / 2), height / 2, 0], wood, high);
  }
  if (!window) return;
  const h = windowProfile.top - windowProfile.y;
  const y = windowProfile.y + h / 2;
  for (const x of [-.309, .309]) block(frame, 'Window casing', [.066, h + .09, .259], [x, y, 0], wood, high);
  for (const windowY of [windowProfile.y, windowProfile.top]) {
    block(frame, 'Projecting lintel and sill', [.689, .073, .277], [0, windowY, 0], m.relief, high);
  }
  for (const x of [-.144, 0, .144]) block(frame, 'Narrow mullion', [.024, h, .088], [x, y, 0], wood, high);
  for (const barY of [y - h / 6, y + h / 6]) {
    block(frame, 'Horizontal glazing bar', [.581, .027, .092], [0, barY, 0], wood, high);
  }
  block(frame, 'Translucent leaded window glass', [.572, h, .018], [0, y, 0], m.glass);
}

function courses(frame, span, x0, bottom, height, high, m, stone, seed, depth = .242) {
  if (span <= .035 || height <= .035) return;
  const rows = Math.max(1, Math.ceil(height / (stone ? (high ? .284 : .443) : (high ? .188 : .338))));
  const step = height / rows;
  for (let row = 0; row < rows; row++) {
    const maxWidth = stone ? (high ? .30 : .58) : (high ? .252 : .49);
    let x = 0;
    while (x < span - .004) {
      const width = x === 0 && (row + seed) % 2 ? maxWidth * .55 : maxWidth;
      const end = span - x - width < .075 ? span : Math.min(x + width, span);
      const w = end - x;
      const margin = Math.min(.012, w * .19, step * .18);
      block(frame, stone ? 'Hammer-dressed stone course' : 'Fired clay brick',
        [w - margin, step - margin, depth + (high && (row + seed) % 3 === 0 ? .012 : 0)],
        [x0 + x + w / 2, bottom + (row + .5) * step, 0],
        (row * 3 + Math.round(x * 13) + seed) % 5 === 0 ? m.relief : m[stone ? 'stone' : 'brick'], high);
      x = end;
    }
  }
}

function masonry(frame, height, family, role, high, m, seed) {
  const stone = family === 'stone';
  const depth = stone ? .232 : .205;
  const opening = role === 'window' || role === 'arrow-loop';
  if (!opening) {
    section(frame, 'Continuous inset mortar core', height, bayWidth, depth - .035, m.mortar);
    courses(frame, bayWidth, -half, 0, height, high, m, stone, seed, depth);
    if (role.includes('stud')) {
      const sign = role === 'leading-stud' ? -1 : 1;
      block(frame, 'Separate timber bond post', [.135, height, depth + .043], [sign * (half - .068), height / 2, 0], m.wood, high);
    } else if (role === 'coping') {
      block(frame, 'Weathered coping course', [bayWidth, Math.min(.086, height * .35), depth + .03],
        [0, height - Math.min(.043, height * .175), 0], m.relief, high);
    }
    return;
  }
  const narrow = role === 'arrow-loop';
  const profile = { x: 0, w: narrow ? .188 : .50, y: height * .35, top: height * .76,
    rise: narrow ? .105 : .155 };
  section(frame, 'Masonry shell with through opening', height, bayWidth, depth - .06, m[family],
    [punchedOpening(profile, high ? 17 : 8)]);
  const flank = half - profile.w / 2 - .045;
  courses(frame, flank, -half, 0, height, high, m, stone, seed, depth);
  courses(frame, flank, half - flank, 0, height, high, m, stone, seed + 1, depth);
  block(frame, 'Tool-cut sill', [profile.w + .11, .085, depth + .095],
    [0, profile.y - .045, 0], m.relief, high);
  block(frame, 'Dressed stone header', [profile.w + .17, .115, depth + .052],
    [0, profile.top + .069, 0], m.relief, high);
  if (high) {
    for (const x of [-profile.w / 2 - .028, profile.w / 2 + .028]) {
      block(frame, 'Dressed jamb', [.051, profile.top - profile.rise - profile.y, depth + .038],
        [x, (profile.top - profile.rise + profile.y) / 2, 0], m.relief, true);
    }
  }
}

function support(parent, height, family, high, m, seed, center = [half, half]) {
  const [x, z] = center;
  const width = family === 'wood' ? .15 + (seed % 3) * .018 : .24 + (seed % 4) * .023;
  if (family === 'wood') {
    block(parent, 'Oak upright', [width, height, width], [x, height / 2, z], m.wood, high);
  } else {
    const count = Math.max(1, Math.ceil(height / (high ? .267 : .484)));
    for (let row = 0; row < count; row++) {
      const w = width + (row % 2) * .022;
      block(parent, 'Dressed pier block', [w, height / count - .012, w],
        [x, (row + .5) * height / count, z], row % 4 ? m[family] : m.relief, high);
    }
  }
  const collar = Math.min(.075, height * .19);
  for (const y of [collar * .51, height - collar * .51]) {
    block(parent, 'Pier shoe or cap', [width + .04, collar, width + .04], [x, y, z], m.relief, high);
  }
}

function arch(frame, height, role, family, high, m) {
  const count = high ? 7 : 4;
  const headOnly = role === 'arch-head';
  const shift = headOnly ? 0 : .32;
  const scaleX = headOnly ? .537 : .39;
  if (!headOnly && role !== 'arch-corner') {
    support(frame, height * .65, family, high, m, 1, [shift, 0]);
  }
  for (let n = 0; n < count; n++) {
    const a = (n + .052) * Math.PI / (2 * count);
    const b = (n + .948) * Math.PI / (2 * count);
    const point = (angle, shell) => new THREE.Vector2(shift - (scaleX + shell) * Math.sin(angle),
      height * .625 + (height * .295 + shell) * (1 - Math.cos(angle)));
    const shape = new THREE.Shape([point(a, 0), point(a, .122), point(b, .122), point(b, 0)]);
    const geometry = new THREE.ExtrudeGeometry(shape, { depth: .250, bevelEnabled: high,
      bevelSize: .008, bevelThickness: .008, bevelSegments: 1 });
    geometry.translate(0, 0, -.125);
    const block = new THREE.Mesh(geometry, n % 3 === 2 ? m.relief : m[family]);
    block.name = 'Cut arch voussoir';
    frame.add(block);
  }
}

function batch(root) {
  root.updateMatrixWorld(true);
  const buckets = new Map();
  root.traverse(node => {
    if (!node.isMesh) return;
    const source = node.geometry;
    const geometry = source.index ? source.toNonIndexed() : source.clone();
    geometry.applyMatrix4(node.matrixWorld);
    if (!buckets.has(node.material)) buckets.set(node.material, []);
    buckets.get(node.material).push(geometry);
  });
  const result = group(null, root.name);
  result.userData = root.userData;
  for (const [material, geometries] of buckets) {
    const mesh = new THREE.Mesh(mergeGeometries(geometries), material);
    mesh.name = material.name;
    result.add(mesh);
    for (const geometry of geometries) geometry.dispose();
  }
  return result;
}

export function buildArchitecture(item, lod, condition, ankhSpec) {
  const id = item.graphic;
  const high = lod === 'high';
  const seed = Number.parseInt(id, 16);
  const root = group(null, `0x${id} ${item.name}`);
  const m = materials(item.family === 'ankh' ? 'stone' : item.family, lod, condition, item.family === 'ankh' ? null : seed);
  root.userData = { graphic: id, axis: item.axis, role: item.role, tileHeightZ: item.heightZ,
    lod, condition, backend: 'threejs', assetVersion: 'next-100-v1' };
  if (item.family === 'ankh') {
    buildAnkhGeometry(root, { side: 1, yawDegrees: 90 }, ankhSpec.lod[lod], ankhSpec.ankh, m, high);
    return batch(root);
  }
  const height = item.heightZ * zUnit;
  if (item.role === 'post') {
    support(root, height, item.family, high, m, seed);
  } else {
    const corner = item.axis === 'xy';
    if (corner) support(root, height, item.family, high, m, seed);
    for (const axis of corner ? ['x', 'y'] : [item.axis]) {
      const frame = side(root, axis);
      if (item.role.startsWith('arch-')) arch(frame, height, item.role, item.family, high, m);
      else if (item.family === 'wood') woodWall(frame, height, item.role, high, m, seed);
      else masonry(frame, height, item.family, item.role, high, m, seed);
    }
  }
  return batch(root);
}
