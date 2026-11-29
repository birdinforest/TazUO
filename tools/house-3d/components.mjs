import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const cube = new THREE.BoxGeometry(1, 1, 1);
const bevel = new RoundedBoxGeometry(1, 1, 1, 1, .065);
const ring = new THREE.TorusGeometry(.047, .008, 8, 20);

export const bayWidth = 1.16;
export const wallHeight = 2.52;
const openingWidth = .78;
const sill = .71;
const head = 1.88;

const materialNames = ['plaster', 'oak', 'floor', 'stone', 'south', 'north', 'glass', 'iron'];

export async function loadMaterials(anisotropy) {
  const loader = new THREE.TextureLoader();
  const definitions = await Promise.all(materialNames.map(async name => {
    const [color, normal, orm] = await Promise.all(['color', 'normal', 'orm'].map(role =>
      loader.loadAsync(`./assets/components/${name}-${role}.png`)));
    color.colorSpace = THREE.SRGBColorSpace;
    for (const texture of [color, normal, orm]) {
      texture.name = texture.image.src.split('/').pop();
      texture.anisotropy = Math.min(anisotropy, 8);
    }
    const glass = name === 'glass';
    return [name, new THREE.MeshStandardMaterial({
      name, map: color, normalMap: normal, aoMap: orm, roughnessMap: orm, metalnessMap: orm,
      aoMapIntensity: .55, metalness: name === 'iron' ? .7 : 0,
      transparent: glass, opacity: glass ? .40 : 1,
      depthWrite: !glass, side: glass ? THREE.DoubleSide : THREE.FrontSide,
    })];
  }));
  const materials = Object.fromEntries(definitions);
  for (const name of ['oak', 'floor', 'stone', 'south', 'north', 'plaster']) {
    const variants = [.87, .96, 1.07].map((tone, i) => {
      const material = materials[name].clone();
      material.name = `${name} tone ${i + 1}`;
      material.color.setScalar(tone);
      return material;
    });
    materials[`${name}Tones`] = [materials[name], ...variants];
  }
  return materials;
}

export function group(parent, name, position = [0, 0, 0]) {
  const part = new THREE.Group();
  part.name = name;
  part.position.set(...position);
  parent?.add(part);
  return part;
}

function mesh(parent, name, geometry, material, position) {
  const object = new THREE.Mesh(geometry, material);
  object.name = name;
  object.position.set(...position);
  object.castShadow = !material.transparent;
  object.receiveShadow = !material.transparent;
  parent.add(object);
  return object;
}

export function block(parent, name, size, position, material, rounded = false) {
  const object = mesh(parent, name, rounded ? bevel : cube, material, position);
  object.scale.set(...size);
  return object;
}

function beam(parent, name, start, end, width, depth, material) {
  const member = block(parent, name, [width, Math.hypot(end[0] - start[0], end[1] - start[1]), depth],
    [(start[0] + end[0]) / 2, (start[1] + end[1]) / 2, start[2]], material, true);
  member.rotation.z = Math.atan2(start[0] - end[0], end[1] - start[1]);
  return member;
}

export function wallBay(parent, kind, m, x = 0, stud = 'middle', windowProfile = {}) {
  const wall = group(parent, kind, [x, 0, 0]);
  const paneled = kind !== 'door-wall';
  const hasWindow = kind === 'window-wall';
  const oak = m.oak;
  const half = bayWidth / 2;
  const frame = .112;
  const midWidth = bayWidth - frame;
  for (const side of [-1, 1]) {
    const postMaterial = stud === 'middle' ? oak : m.plaster;
    block(wall, 'Vertical bay edge', [frame / 2, wallHeight, stud === 'middle' ? .212 : .154],
      [side * (half - frame / 4), wallHeight / 2, 0], postMaterial, stud === 'middle');
  }
  const railWidth = stud === 'middle' ? midWidth : bayWidth;
  block(wall, 'Upper oak rail', [railWidth, .16, .206], [0, wallHeight - .08, 0], oak, true);
  if (paneled) block(wall, 'Lower oak rail', [railWidth, .15, .206], [0, .075, 0], oak, true);

  function infill(width, height, x, y) {
    return block(wall, 'Solid lime plaster', [width, height, .154], [x, y, 0], m.plaster);
  }
  if (hasWindow) {
    const { opening = openingWidth, bottom = sill, top = head, offset = 0 } = windowProfile;
    const leftEdge = offset - opening / 2;
    const rightEdge = offset + opening / 2;
    const between = (bottom + top) / 2;
    infill(leftEdge + midWidth / 2, top - bottom, (leftEdge - midWidth / 2) / 2, between);
    infill(midWidth / 2 - rightEdge, top - bottom, (rightEdge + midWidth / 2) / 2, between);
    infill(midWidth, bottom - .15, 0, (bottom + .15) / 2);
    infill(midWidth, wallHeight - .16 - top, 0, (wallHeight - .16 + top) / 2);
    windowUnit(wall, m, [offset, bottom, 0], {
      ...windowProfile, width: opening + .08, height: top - bottom,
    });
  } else if (paneled) {
    infill(midWidth, wallHeight - .31, 0, (wallHeight - .01) / 2);
    if (kind === 'brace-left' || kind === 'brace-right') {
      const sign = kind === 'brace-left' ? 1 : -1;
      for (const side of [-1, 1]) {
        beam(wall, 'Diagonal oak brace', [-sign * .37, .14, side * .078],
          [sign * .39, wallHeight - .15, side * .078], .115, .080, oak);
      }
    } else if (stud === 'middle') {
      block(wall, 'Intermediate stud', [.086, wallHeight - .28, .214], [0, wallHeight / 2, 0], oak, true);
    }
    if (stud === 'left' || stud === 'right') {
      block(wall, 'Edge stud', [.103, wallHeight, .218],
        [(stud === 'left' ? -1 : 1) * (half - .052), wallHeight / 2, 0], oak, true);
    }
  } else {
    const doorHeight = 2.02;
    infill(midWidth, wallHeight - .16 - doorHeight, 0, (wallHeight - .16 + doorHeight) / 2);
    doorUnit(wall, m);
  }
  return wall;
}

export function windowUnit(parent, m, position = [0, 0, 0], profile = {}) {
  const part = group(parent, 'Timber casement', position);
  const { width = openingWidth + .08, height = head - sill, columns = 3, rows = 4,
    frame = .082, bar = .036, barDepth = .105, barZ = .020, paneDepth = 0,
    sillWidth = width + .11, sillDepth = .30, sillHeight = .091, sillZ = .028,
    headRail = frame, bottomRail = frame,
    frameMaterial = m.oak } = profile;
  for (const side of [-1, 1]) {
    block(part, 'Jamb', [frame, height, .22], [side * (width - frame) / 2, height / 2, 0], frameMaterial, true);
  }
  block(part, 'Window sill', [sillWidth, sillHeight, sillDepth], [0, .032, sillZ], profile.sillMaterial ?? m.oak, true);
  block(part, 'Window head', [width, headRail, .225], [0, height - headRail / 2, 0], frameMaterial, true);
  const clearWidth = width - 2 * frame;
  const clearHeight = height - headRail - bottomRail;
  for (let col = 1; col < columns; col++) {
    block(part, 'Vertical mullion', [bar, clearHeight, barDepth],
      [(col / columns - .5) * clearWidth, bottomRail + clearHeight / 2, barZ], m.oak, true);
  }
  for (let row = 1; row < rows; row++) {
    block(part, 'Horizontal crossbar', [clearWidth, bar, barDepth],
      [0, bottomRail + row * clearHeight / rows, barZ], m.oak, true);
  }
  for (let row = 0; row < rows; row++) {
    for (let col = 0; col < columns; col++) {
      block(part, 'Glazed pane', [clearWidth / columns - .027, clearHeight / rows - .027, .018],
        [((col + .5) / columns - .5) * clearWidth, bottomRail + (row + .5) * clearHeight / rows, paneDepth], m.glass);
    }
  }
  return part;
}

export function doorUnit(parent, m, { exterior = false } = {}) {
  const part = group(parent, 'Planked oak door');
  const height = 2.02;
  const frameWidth = bayWidth - .112;
  const jamb = .093;
  for (const sign of [-1, 1]) {
    block(part, 'Door jamb', [jamb, height, .23], [sign * (frameWidth - jamb) / 2, height / 2, 0], m.oak, true);
  }
  block(part, 'Lintel', [frameWidth, .12, .25], [0, height - .06, .014], m.oak, true);
  block(part, 'Stone threshold', [frameWidth, .063, .26], [0, .0315, .014], m.stone, true);
  const width = frameWidth - 2 * jamb - .018;
  const hinge = group(part, 'Door leaf hinge', [-width / 2, .065, 0]);
  const boards = exterior ? [.19, .22, .17, .22, .20] : Array(5).fill(.2);
  if (exterior) {
    block(hinge, 'Recessed dark backing behind door joints', [width - .009, 1.815, .042],
      [width / 2, .907, -.024], m.oak, true);
  }
  let edge = 0;
  for (const [i, fraction] of boards.entries()) {
    const span = fraction * width;
    const panel = block(hinge, `Door board ${i + 1}`, [span - (exterior ? .012 : .004), 1.818 - (exterior ? (i % 3) * .004 : 0), .078],
      [edge + span / 2, .909, 0], m.oakTones[i % 4], true);
    if (exterior) panel.userData.wornFurniture = true;
    edge += span;
  }
  for (const y of [.39, 1.43]) {
    block(hinge, 'Rear cross rail', [width - .05, .135, .045], [width / 2, y, -.049], m.oak, true);
    if (exterior) {
      const strap = new THREE.Shape();
      strap.moveTo(-.035, -.034);
      strap.lineTo(.33, -.022);
      strap.lineTo(.41, 0);
      strap.lineTo(.33, .022);
      strap.lineTo(-.035, .034);
      strap.closePath();
      mesh(hinge, 'Tapered forged hinge strap',
        new THREE.ExtrudeGeometry(strap, { depth: .026, bevelEnabled: false }), m.iron, [0, y, .043]);
      mesh(hinge, 'Rolled iron hinge knuckle',
        new THREE.CylinderGeometry(.026, .026, .105, 12), m.iron, [-.028, y, .06]);
    } else {
      block(hinge, 'Forged hinge strap', [.42, .055, .028], [.20, y, .046], m.iron, true);
    }
    for (const x of [.05, .22, .38]) {
      block(hinge, 'Rivet head', [.025, .025, .020], [x, y, .064], m.iron, true);
    }
  }
  block(hinge, 'Lock plate', [.097, .157, .024], [width - .115, .95, .049], m.iron, true);
  if (exterior) {
    block(hinge, 'Round lug of forged pull', [.040, .040, .035], [width - .115, .984, .076], m.iron, true);
    mesh(hinge, 'Raised iron ring pull', new THREE.TorusGeometry(.048, .009, 8, 20),
      m.iron, [width - .115, .927, .101]);
  } else {
    mesh(hinge, 'Ring pull', ring, m.iron, [width - .115, .934, .076]);
  }
  return part;
}

export function foundationBay(parent, m, width = bayWidth) {
  const part = group(parent, 'Two-course rubble footing');
  for (let course = 0; course < 2; course++) {
    const spans = course === 0 ? [.24, .29, .25, .22] : [.15, .24, .29, .19, .13];
    let x = -width / 2;
    spans.forEach((fraction, i) => {
      const size = width * fraction;
      block(part, 'Dressed rubble block', [size - .007, .151, .30],
        [x + size / 2, .080 + course * .154, i % 2 * .01], m.stoneTones[(i * 3 + course) % 4], true);
      x += size;
    });
  }
  return part;
}

export function steps(parent, m) {
  const part = group(parent, 'Two masonry steps');
  for (let tread = 0; tread < 2; tread++) {
    const width = 1.45 - tread * .15;
    const depth = .59 - tread * .24;
    for (let blockIndex = 0; blockIndex < 3; blockIndex++) {
      block(part, 'Stone tread block', [width / 3 - .009, .145, depth],
        [(blockIndex - 1) * width / 3, .0725 + tread * .145, .035 - tread * .11],
        m.stoneTones[(tread + blockIndex) % 4], true);
    }
  }
  return part;
}

export function floorBay(parent, m, length = bayWidth) {
  const part = group(parent, 'Tongue and groove floor bay');
  for (let i = 0; i < 5; i++) {
    block(part, 'Floorboard', [bayWidth / 5 - .006, .075, length - .006],
      [(i - 2) * bayWidth / 5, .0375, 0], m.floorTones[(i * 3) % 4], true);
  }
  return part;
}

function solidProfile(points, depth) {
  const face = new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y)));
  const geometry = new THREE.ExtrudeGeometry(face, { depth, bevelEnabled: false });
  geometry.translate(0, 0, -depth / 2);
  return geometry;
}

export function gable(parent, m, width = bayWidth * 4, height = 1.26) {
  const part = group(parent, 'Oak-board gable');
  const half = width / 2;
  const boardWidth = width / 20;
  for (let i = 0; i < 20; i++) {
    const left = -half + i * boardWidth + .002;
    const right = left + boardWidth - .004;
    const y = x => .07 + height * (1 - Math.abs(x) / half);
    const geometry = solidProfile([[left, 0], [right, 0], [right, y(right)], [left, y(left)]], .135);
    const uv = geometry.getAttribute('uv');
    for (let k = 0; k < uv.count; k++) {
      uv.setXY(k, (uv.getX(k) - left) / boardWidth, uv.getY(k) / (height + .07));
    }
    mesh(part, 'Scribed gable board', geometry, m.oakTones[i % 4], [0, 0, 0]);
  }
  block(part, 'Tie beam', [width + .03, .17, .21], [0, .034, 0], m.oak, true);
  block(part, 'King post', [.14, height, .21], [0, height / 2 + .036, 0], m.oak, true);
  for (const side of [-1, 1]) {
    beam(part, 'Raking barge timber', [side * (half + .01), .063, 0], [0, height + .067, 0], .10, .214, m.oak);
  }
  return part;
}

const shingleShapes = [
  [[-.50, -.46], [-.30, -.54], [.36, -.52], [.49, -.43], [.46, .5], [-.47, .49]],
  [[-.49, -.44], [-.42, -.53], [.35, -.56], [.50, -.41], [.48, .48], [-.45, .51]],
  [[-.48, -.46], [-.28, -.53], [.37, -.49], [.50, -.45], [.45, .5], [-.47, .48]],
].map(points => {
  const geometry = solidProfile(points, .047);
  const uv = geometry.getAttribute('uv');
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) + .5, uv.getY(i) + .53);
  return geometry;
});

export function shingle(parent, m, direction, position, width = .425, length = .51, variant = 0) {
  const object = mesh(parent, 'Hand-split shingle', shingleShapes[variant % 3],
    m[`${direction}Tones`][variant % 4], position);
  object.scale.set(width, length, 1);
  // Lift the eave lip above the exposed top of the lower course.
  object.rotation.x = -.20;
  return object;
}

export function roofSlope(parent, m, direction, width = bayWidth + .10, length = 1.24, options = {}) {
  const part = group(parent, direction === 'south' ? 'South shingle assembly' : 'North shingle assembly');
  const { rows = Math.ceil(length / .38), columns = Math.ceil(width / .43),
    framing = true, phase = 0, staggerStart = 0 } = options;
  const rowStep = length / rows;
  const columnStep = width / columns;
  block(part, 'Roof decking', [width, length, .07], [0, 0, -.057], m.oak);
  if (framing) {
    block(part, 'Eave fascia', [width + .05, .084, .14], [0, -length / 2 + .007, -.085], m.oak, true);
    for (let i = 0; i <= Math.ceil(width / bayWidth); i++) {
      const x = width * i / Math.ceil(width / bayWidth) - width / 2;
      block(part, 'Rafter', [.11, length + .012, .12], [x, 0, -.122], m.oak, true);
    }
  }
  for (let row = 0; row < rows; row++) {
    const run = group(part, `Shingle course ${row + 1}`);
    const y = -length / 2 + (row + .58) * rowStep;
    const stagger = (row + staggerStart) % 2 ? columnStep / 2 : 0;
    for (let col = -1; col < columns; col++) {
      const left = Math.max(-width / 2, -width / 2 + col * columnStep + stagger);
      const right = Math.min(width / 2, -width / 2 + (col + 1) * columnStep + stagger);
      if (right - left < .08) continue;
      const seed = ((row + 1) * 737 + (col + 2) * 367 + phase) % 19;
      shingle(run, m, direction, [(left + right) / 2, y + (seed % 3 - 1) * .011, .020 + (seed % 3) * .003],
        right - left - .017, rowStep * 1.27, seed);
    }
  }
  return part;
}

export function ridge(parent, m, width = bayWidth) {
  const part = group(parent, 'Angled ridge cap');
  for (const sign of [-1, 1]) {
    const board = block(part, 'Ridge board', [width, .070, .23], [0, -.035, sign * .10], m.oak, true);
    board.rotation.x = sign * .50;
  }
  return part;
}

export const components = [
  { key: 'post', label: '立柱灰泥墙', graphic: '0133', material: 'plaster', make: (p, m) => wallBay(p, 'post', m) },
  { key: 'brace-left', label: '左斜撑灰泥墙', graphic: '0130', material: 'oak', make: (p, m) => wallBay(p, 'brace-left', m) },
  { key: 'brace-right', label: '右斜撑灰泥墙', graphic: '012E', material: 'oak', make: (p, m) => wallBay(p, 'brace-right', m) },
  { key: 'window-wall', label: '带窗开洞墙', graphic: '0156', material: 'plaster', make: (p, m) => wallBay(p, 'window-wall', m) },
  { key: 'door-wall', label: '带门开洞墙', graphic: '0720', material: 'oak', make: (p, m) => wallBay(p, 'door-wall', m) },
  { key: 'casement', label: '格窗与玻璃', graphic: '0156', material: 'glass', make: windowUnit },
  { key: 'door', label: '木门与铁件', graphic: '0720', material: 'iron', make: doorUnit },
  { key: 'footing', label: '双层石基', graphic: '001F', material: 'stone', make: foundationBay },
  { key: 'stairs', label: '石阶', graphic: '001F', material: 'stone', make: steps },
  { key: 'floor', label: '木地板模块', graphic: '0720', material: 'floor', make: floorBay },
  { key: 'gable', label: '山墙木板与梁', graphic: '0720', material: 'oak', make: gable },
  { key: 'south-roof', label: '南坡瓦片模块', graphic: '05CF', material: 'south', make: (p, m) => roofSlope(p, m, 'south') },
  { key: 'north-roof', label: '北坡瓦片模块', graphic: '05D0', material: 'north', make: (p, m) => roofSlope(p, m, 'north') },
  { key: 'shingle', label: '单片劈制木瓦', graphic: '05CF', material: 'south', make: (p, m) => {
    const part = group(p, 'Single shingle');
    shingle(part, m, 'south', [0, .07, 0]);
    part.rotation.x = -Math.PI / 2;
    part.position.y = .07;
    return part;
  } },
  { key: 'ridge', label: '双板屋脊', graphic: '0720', material: 'oak', make: ridge },
];

export function buildKit(materials) {
  const kit = group(null, 'Skara modular building kit');
  components.forEach(({ key, make, graphic }, index) => {
    const part = make(kit, materials);
    part.name = key;
    part.userData.sourceGraphic = `0x${graphic}`;
    part.position.set((index % 4 - 1.5) * 4.9, 0, Math.floor(index / 4) * 2.4);
  });
  return kit;
}
