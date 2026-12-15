import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { bayWidth, block, floorBay, group, roofSlope, wallBay, wallHeight } from './components.mjs';
import { archedBay, mapCasement, stoneStairs, wallQuoins } from './map-details.mjs';

const heightUnit = wallHeight / 20;
const roofRise = 3 * heightUnit;
const roofAngle = Math.atan2(roofRise, bayWidth);
const roofLowOffset = 4.1;
const roofKinds = new Set(['roof-south', 'roof-north', 'ridge']);
const half = bayWidth / 2;

export function mapPoint(x, y, z, origin) {
  return new THREE.Vector3((x - origin[0]) * bayWidth, (z - origin[2]) * heightUnit, (y - origin[1]) * bayWidth);
}

export function mapPixel(x, y, z, origin) {
  const dx = x - origin[0];
  const dy = y - origin[1];
  return new THREE.Vector2((dx - dy) * 22, (dx + dy) * 22 - (z - origin[2]) * 4);
}

// The orthographic frustum compensates for UO's equal 22 px steps in both
// screen axes. Horizontal and vertical frustum scales are intentionally independent.
export function modelCamera(widthPixels, heightPixels, centerX, centerY) {
  const horizontalScale = 22 * Math.SQRT2 / bayWidth;
  const verticalStep = 22 / bayWidth;
  const heightScale = 4 / heightUnit;
  const verticalScale = Math.hypot(Math.SQRT2 * verticalStep, heightScale);
  const camera = new THREE.OrthographicCamera(
    (centerX - widthPixels / 2) / horizontalScale, (centerX + widthPixels / 2) / horizontalScale,
    (-centerY + heightPixels / 2) / verticalScale, (-centerY - heightPixels / 2) / verticalScale, .1, 160,
  );
  camera.position.set(35, 35 * 2 * verticalStep / heightScale, 35);
  camera.lookAt(0, 0, 0);
  camera.updateMatrixWorld();
  return camera;
}

function spriteQuadMesh(data, texture, roof) {
  const positions = [];
  const uv = [];
  const { origin, graphics, sprites, atlasSize } = data;
  const ordered = data.instances
    .filter(inst => roofKinds.has(graphics[inst.graphic].kind) === roof)
    .sort((a, b) => {
      const depth = (v) => (v.x + v.y) * 100 + v.z + graphics[v.graphic].priorityBias;
      return depth(a) - depth(b) || a.staticsOffset - b.staticsOffset;
    });
  for (const { graphic, hue, x, y, z } of ordered) {
    const p = mapPixel(x, y, z, origin);
    const { rect: [sx, sy, width, height], anchor: [ax, ay] } = sprites[`${graphic}/${hue}`];
    const left = p.x + ax;
    const top = -p.y - ay;
    const corners = [[left, top], [left, top - height], [left + width, top - height], [left + width, top]];
    const coords = [[sx, sy], [sx, sy + height], [sx + width, sy + height], [sx + width, sy]];
    const depth = (x + y - origin[0] - origin[1]) * .02 + (z + graphics[graphic].priorityBias) * .0002;
    for (const i of [0, 1, 2, 0, 2, 3]) {
      positions.push(...corners[i], depth);
      uv.push(coords[i][0] / atlasSize[0], 1 - coords[i][1] / atlasSize[1]);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  return new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: texture, alphaTest: .5, toneMapped: false }));
}

export function buildSpriteScene(data, texture) {
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.magFilter = texture.minFilter = THREE.NearestFilter;
  texture.generateMipmaps = false;
  const base = spriteQuadMesh(data, texture, false);
  const roof = spriteQuadMesh(data, texture, true);
  const scene = new THREE.Scene().add(base, roof);
  return { scene, roof };
}

function alignWall(part, axis) {
  if (axis === 'x') {
    part.position.z += half;
  } else {
    part.position.x += half;
    part.rotation.y = Math.PI / 2;
  }
}

function shade(source, name, color) {
  const material = source.clone();
  material.name = name;
  material.color.set(color);
  return material;
}

function masonry(parent, kind, materials, height, axis, graphic, flush) {
  if (kind === 'masonry-window') {
    archedBay(parent, materials, height, axis, flush);
    return;
  }
  const panel = block(parent, 'Lower lime plaster', [bayWidth, height, .21], [0, height / 2, 0], materials.lime);
  panel.userData.flushWall = flush;
  if (kind === 'masonry-left' || kind === 'masonry-right') {
    wallQuoins(parent, kind, materials, height, graphic, flush);
  }
}

function pitchedModule(parent, m, faceSign, depth, lowElevation, p) {
  const material = faceSign === 1 ? 'south' : 'north';
  const length = depth / Math.cos(roofAngle);
  const row = roofSlope(parent, m, material, bayWidth, length, {
    framing: false,
    rows: depth === half ? 2 : 3,
    columns: 2,
    phase: (p.x * 13 + p.y * 7) % 19,
    staggerStart: p.y % 2,
  });
  row.position.y = (lowElevation + 3 * depth / bayWidth / 2) * heightUnit - .044;
  row.rotation.set(-Math.PI / 2 + roofAngle, faceSign === 1 ? 0 : Math.PI, 0, 'YXZ');
  return row;
}

function instantiate(parent, p, spec, m, origin, wallTiles) {
  const point = mapPoint(p.x, p.y, p.z, origin);
  const part = group(parent, `0x${p.graphic} · ${p.x}, ${p.y}, ${p.z}`, point.toArray());
  part.userData = { ...p, facing: spec.axis, height: spec.height };

  const { kind, axis } = spec;
  const h = spec.height * heightUnit;
  const isMasonry = kind.startsWith('masonry');
  if (wallTiles && (isMasonry || kind.startsWith('timber') || kind.startsWith('brace') || kind === 'casement')) {
    part.userData.wallTile = true;
  }
  if (roofKinds.has(kind)) {
    if (kind === 'ridge') {
      for (const face of [-1, 1]) {
        pitchedModule(part, m, face, half, roofLowOffset, p).position.z = face * half / 2;
        const cap = block(part, 'Overlapping ridge shingle', [bayWidth - .016, .042, .145],
          [0, (roofLowOffset + 1.5) * heightUnit + .008, face * .065],
          (face === 1 ? m.southTones : m.northTones)[2], true);
        cap.rotation.x = face * roofAngle;
      }
    } else {
      pitchedModule(part, m, kind === 'roof-south' ? 1 : -1, bayWidth, roofLowOffset, p);
    }
    return;
  }
  if (kind === 'floor') {
    floorBay(part, m).position.y = -.075;
    return;
  }
  if (kind === 'footing') {
    const blockWidth = bayWidth / 2;
    for (const x of [-1, 1]) for (const z of [-1, 1]) {
      block(part, 'Stone paving block', [blockWidth - .010, h, blockWidth - .010],
        [x * blockWidth / 2, h / 2, z * blockWidth / 2], m.stoneTones[(x + z + 4) % 4], true);
    }
    return;
  }
  if (kind === 'stairs') {
    stoneStairs(part, p, m, h);
    return;
  }
  if (axis === 'point') {
    if (wallTiles && isMasonry) {
      const core = block(part, 'Flush corner tile plaster core', [.21, h, .21], [half, h / 2, half], m.lime);
      core.userData.flushWall = true;
      for (let i = 0; i < 6; i++) {
        const size = i % 2 === 0 ? .294 : .251;
        block(part, 'Alternating wrapped corner stone', [size, h / 6 - .014, size],
          [half, (i + .5) * h / 6, half], m.quoinTones[i % 3], true);
      }
    } else {
      block(part, kind, [.16, h, .16], [half, h / 2, half], kind === 'timber-post' ? m.oak : m.sandstone, true);
    }
    return;
  }
  if (wallTiles && kind === 'masonry-corner') {
    const core = block(part, 'Square joint between return walls', [.105, h, .105],
      [half + .0525, h / 2, half + .0525], m.lime);
    core.userData.flushWall = true;
  }
  const sides = axis === 'xy' ? ['x', 'y'] : [axis];
  for (const side of sides) {
    const wall = group(part, `${side} edge`);
    alignWall(wall, side);
    if (kind === 'gable-fill') {
      block(wall, 'Raked plaster infill course', [bayWidth, h, .16], [0, h / 2, 0], m.lime);
    } else if (kind === 'rail') {
      block(wall, 'Balustrade top', [bayWidth, .10, .11], [0, h - .05, 0], m.oak, true);
      for (const x of [-.39, 0, .39]) {
        block(wall, 'Baluster', [.060, h, .060], [x, h / 2, 0], m.oak, true);
      }
    } else if (kind.startsWith('masonry')) {
      masonry(wall, kind === 'masonry-corner' ? (side === 'x' ? 'masonry-right' : 'masonry-left') : kind, m, h, side, p.graphic, wallTiles);
    } else if (kind === 'casement') {
      mapCasement(wall, side, m).scale.y = h / wallHeight;
    } else {
      const variant = {
        'brace-up': 'brace-left',
        'brace-down': 'brace-right',
        'timber-corner': side === 'x' ? 'brace-left' : 'brace-right',
      }[kind] ?? 'post';
      const stud = kind === 'timber-left' || kind === 'timber-right' ? kind.slice(7) : 'none';
      const bay = wallBay(wall, variant, m, 0, stud);
      bay.scale.y = h / wallHeight;
    }
  }
}

export function bakeMeshes(result, nodes, origin, mapGeometry) {
  const buckets = new Map();
  for (const node of nodes) {
    const material = node.material;
    if (!buckets.has(material)) buckets.set(material, []);
    const geometry = node.geometry.index ? node.geometry.toNonIndexed() : node.geometry.clone();
    geometry.applyMatrix4(node.matrixWorld);
    mapGeometry?.(geometry, node);
    geometry.translate(-origin.x, -origin.y, -origin.z);
    buckets.get(material).push(geometry);
  }
  for (const [material, geometries] of buckets) {
    const combined = mergeGeometries(geometries);
    const mesh = new THREE.Mesh(combined, material);
    mesh.castShadow = mesh.receiveShadow = !material.transparent;
    result.add(mesh);
    for (const geometry of geometries) geometry.dispose();
  }
  return result;
}

function batch(source, mapGeometry, wallTiles) {
  source.updateMatrixWorld(true);
  const result = group(null, source.name);
  const origin = new THREE.Vector3();
  if (source.userData.wallTile) {
    result.userData = { ...source.userData };
    source.getWorldPosition(origin);
    result.position.copy(origin);
  }
  const meshes = [];
  function gather(node) {
    if (wallTiles && node !== source && node.userData.wallTile) {
      const tile = batch(node, mapGeometry, wallTiles);
      if (tile.children.length) result.add(tile);
      return;
    }
    if (node.isMesh) meshes.push(node);
    node.children.forEach(gather);
  }
  gather(source);
  return bakeMeshes(result, meshes, origin, mapGeometry);
}

export function buildMapModel(data, materials, { prepare, mapGeometry, wallTiles = false, assemble } = {}) {
  const m = {
    ...materials,
    lime: shade(materials.plaster, 'Pale lime plaster', '#fff9eb'),
    sandstone: materials.quoin,
    sashWood: shade(materials.oak, 'Dark Skara window oak', '#e4cab5'),
    mouldingOak: shade(materials.oak, 'Warm oak moulding', new THREE.Color('#fff2da').multiplyScalar(1.48)),
    windowApron: shade(materials.plaster, 'Pale bevel in timber window casing', new THREE.Color('#fff1ce').multiplyScalar(1.19)),
    paleSill: shade(materials.plaster, 'Pale cut stone sill', new THREE.Color('#fff9e9').multiplyScalar(1.25)),
    revealStone: shade(materials.plaster, 'Shaded cut stone reveals', '#b19c7d'),
    quoinTones: ['#f1dfc6', '#fff4dc', '#e1ceb2'].map((color, i) =>
      shade(materials.quoin, `Map sandstone course ${i + 1}`, color)),
    tread: ['#fff9ef', '#edebe7', '#dedcd7'].map((color, i) =>
      shade(materials.stair, `Map natural stair tread ${i + 1}`, color)),
    huedTread: ['#fff9f2', '#e6e1da', '#d5d2cc'].map((color, i) =>
      shade(materials['stair-hue'], `Map Hue 2915 stair tread ${i + 1}`, color)),
    riser: shade(materials.stair, 'Shaded stair riser', new THREE.Color().setScalar(.38)),
    huedRiser: shade(materials['stair-hue'], 'Shaded Hue 2915 stair riser', new THREE.Color().setScalar(.24)),
    southTones: materials.southTones.map((material, i) => {
      const tint = new THREE.Color('#dadce1').multiply(material.color);
      return shade(material, `Map south shingle ${i + 1}`, tint);
    }),
    northTones: materials.northTones.map((material, i) => {
      const tint = new THREE.Color('#c6c8ce').multiply(material.color);
      return shade(material, `Map north shingle ${i + 1}`, tint);
    }),
  };
  const structure = group(null, 'Map structural statics');
  const roof = group(null, 'Map roof statics');
  for (const p of data.instances) {
    const graphic = data.graphics[p.graphic];
    instantiate(roofKinds.has(graphic.kind) ? roof : structure, p, graphic, m, data.origin, wallTiles);
  }
  const parts = prepare?.({ data, structure, roof, materials: m }) ?? [structure, roof];
  const model = assemble ? assemble(parts, mapGeometry)
    : group(null, 'Skara map building').add(...parts.map(part => batch(part, mapGeometry, wallTiles)));
  return { model, source: [structure, roof], parts };
}
