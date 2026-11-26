import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { bayWidth, block, floorBay, group, roofSlope, wallBay, wallHeight } from './components.mjs';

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

function archedWall(parent, material, height) {
  const shape = new THREE.Shape();
  shape.moveTo(-half, 0);
  shape.lineTo(half, 0);
  shape.lineTo(half, height);
  shape.lineTo(-half, height);
  shape.closePath();
  const opening = new THREE.Path();
  const radius = .158;
  const spring = height * .65;
  const bottom = height * .35;
  opening.moveTo(-radius, bottom);
  opening.lineTo(-radius, spring);
  opening.absarc(0, spring, radius, Math.PI, 0, true);
  opening.lineTo(radius, bottom);
  opening.closePath();
  shape.holes.push(opening);
  const geometry = new THREE.ExtrudeGeometry(shape, { depth: .21, bevelEnabled: false, curveSegments: 8 });
  geometry.translate(0, 0, -.105);
  const uv = geometry.getAttribute('uv');
  for (let i = 0; i < uv.count; ++i) uv.setXY(i, uv.getX(i) / bayWidth + .5, uv.getY(i) / height);
  parent.add(new THREE.Mesh(geometry, material));
  block(parent, 'Stone window sill', [.37, .062, .30], [0, bottom - .016, .017], material, true);
}

function masonry(parent, kind, m, height) {
  if (kind === 'masonry-window') {
    archedWall(parent, m.lime, height);
    return;
  }
  block(parent, 'Lower lime plaster', [bayWidth, height, .21], [0, height / 2, 0], m.lime);
  if (kind === 'masonry-left' || kind === 'masonry-right') {
    const x = (kind === 'masonry-left' ? -1 : 1) * (half - .13);
    for (let i = 0; i < 6; i++) {
      block(parent, 'Bonded sandstone quoin', [.21 + (i % 2) * .08, height / 6 - .009, .256],
        [x, height * (i + .5) / 6, .02], m.sandstone, true);
    }
  }
}

function pitchedModule(parent, m, faceSign, depth, lowElevation) {
  const material = faceSign === 1 ? 'south' : 'north';
  const length = depth / Math.cos(roofAngle);
  const row = roofSlope(parent, m, material, bayWidth, length, false);
  row.position.y = (lowElevation + 3 * depth / bayWidth / 2) * heightUnit - .044;
  row.rotation.set(-Math.PI / 2 + roofAngle, faceSign === 1 ? 0 : Math.PI, 0, 'YXZ');
  return row;
}

function instantiate(parent, p, spec, m, origin) {
  const point = mapPoint(p.x, p.y, p.z, origin);
  const part = group(parent, `0x${p.graphic} · ${p.x}, ${p.y}, ${p.z}`, point.toArray());
  part.userData = { ...p, facing: spec.axis, height: spec.height };

  const { kind, axis } = spec;
  const h = spec.height * heightUnit;
  if (roofKinds.has(kind)) {
    if (kind === 'ridge') {
      for (const face of [-1, 1]) {
        pitchedModule(part, m, face, half, roofLowOffset).position.z = face * half / 2;
        const cap = block(part, 'Overlapping ridge shingle', [bayWidth - .016, .042, .145],
          [0, (roofLowOffset + 1.5) * heightUnit + .008, face * .065],
          (face === 1 ? m.southTones : m.northTones)[2], true);
        cap.rotation.x = face * roofAngle;
      }
    } else {
      pitchedModule(part, m, kind === 'roof-south' ? 1 : -1, bayWidth, roofLowOffset);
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
    part.rotation.y = Math.PI / 2;
    const mtl = p.hue ? m.huedStone : m.stone;
    for (let i = 0; i < 3; i++) {
      const stepW = p.graphic === '0752' ? bayWidth : bayWidth * (1 - i * .16);
      const stepH = h * (3 - i) / 3;
      const offset = (bayWidth - stepW) * (p.graphic === '0756' ? -.5 : .5);
      block(part, 'Shaped stone tread', [stepW - .008, stepH, bayWidth / 3 - .008],
        [offset, stepH / 2, (i - 1) * bayWidth / 3], mtl, true);
    }
    return;
  }
  if (axis === 'point') {
    block(part, kind, [.16, h, .16], [half, h / 2, half], kind === 'timber-post' ? m.oak : m.sandstone, true);
    return;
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
      masonry(wall, kind === 'masonry-corner' ? (side === 'x' ? 'masonry-right' : 'masonry-left') : kind, m, h);
    } else {
      const variant = {
        casement: 'window-wall',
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

function batch(source) {
  const buckets = new Map();
  source.updateMatrixWorld(true);
  source.traverse(node => {
    if (!node.isMesh) return;
    const material = node.material;
    if (!buckets.has(material)) buckets.set(material, []);
    const geometry = node.geometry.index ? node.geometry.toNonIndexed() : node.geometry.clone();
    geometry.applyMatrix4(node.matrixWorld);
    buckets.get(material).push(geometry);
  });
  const result = group(null, source.name);
  for (const [material, geometries] of buckets) {
    const combined = mergeGeometries(geometries);
    const mesh = new THREE.Mesh(combined, material);
    mesh.castShadow = mesh.receiveShadow = !material.transparent;
    result.add(mesh);
    for (const geometry of geometries) geometry.dispose();
  }
  return result;
}

export function buildMapModel(data, materials) {
  const m = {
    ...materials,
    lime: shade(materials.plaster, 'Pale lime plaster', '#fff9eb'),
    sandstone: shade(materials.stone, 'Sandstone quoins', '#d5bd98'),
    huedStone: shade(materials.stone, 'Map hue 2915 tint', '#ccd4df'),
    southTones: materials.southTones.map((material, i) => {
      const tint = new THREE.Color('#bac4d2').multiply(material.color);
      return shade(material, `Map south shingle ${i + 1}`, tint);
    }),
    northTones: materials.northTones.map((material, i) => {
      const tint = new THREE.Color('#b3b9c5').multiply(material.color);
      return shade(material, `Map north shingle ${i + 1}`, tint);
    }),
  };
  const structure = group(null, 'Map structural statics');
  const roof = group(null, 'Map roof statics');
  for (const p of data.instances) {
    const graphic = data.graphics[p.graphic];
    instantiate(roofKinds.has(graphic.kind) ? roof : structure, p, graphic, m, data.origin);
  }
  return { model: group(null, 'Skara map building').add(batch(structure), batch(roof)), source: [structure, roof] };
}
