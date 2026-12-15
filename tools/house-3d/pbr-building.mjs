import * as THREE from 'three';
import { bayWidth, block, doorUnit, group, roofSlope } from './components.mjs';
import { mapCasement } from './map-details.mjs';
import { buildMapModel, mapPoint } from './map-building.mjs';
import { applyPbrUVs } from './pbr-uv.mjs';
import { weatherSurface } from './weathered-geometry.mjs';

const half = bayWidth / 2;
const deckThickness = .07;

function surface(frame, name, points, depth, material, position, yaw) {
  const shape = new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y)));
  const geometry = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: false });
  geometry.translate(0, 0, -depth / 2);
  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = name;
  mesh.position.set(...position);
  mesh.rotation.y = yaw;
  frame.add(mesh);
  return mesh;
}

function roofLayout(data) {
  const byKind = kind => data.instances.filter(p => data.graphics[p.graphic].kind === kind);
  const south = byKind('roof-south');
  const north = byKind('roof-north');
  const ridge = byKind('ridge');
  const min = (items, key) => Math.min(...items.map(p => p[key]));
  const max = (items, key) => Math.max(...items.map(p => p[key]));
  const eaveNorth = north.find(p => p.y === min(north, 'y'));
  const eaveSouth = south.find(p => p.y === max(south, 'y'));
  const p = (x, y, z) => mapPoint(x, y, z, data.origin);
  return {
    left: p(min(ridge, 'x'), 0, 0).x - half,
    right: p(max(ridge, 'x'), 0, 0).x + half,
    north: p(0, eaveNorth.y, 0).z - half,
    south: p(0, eaveSouth.y, 0).z + half,
    ridge: p(0, ridge[0].y, 0).z,
  };
}

function topsAtRoof(roof, layout) {
  const deck = { north: null, south: null };
  roof.updateMatrixWorld(true);
  for (const part of roof.children) {
    const z = part.position.z;
    if (z < layout.ridge && !deck.north) deck.north = part.getObjectByName('Roof decking');
    if (z > layout.ridge && !deck.south) deck.south = part.getObjectByName('Roof decking');
  }
  // Each map slope is planar. Derive the exact plane from a constructed deck module.
  const plane = name => {
    const mesh = deck[name];
    const a = mesh.localToWorld(new THREE.Vector3(0, -.5, -.5));
    const b = mesh.localToWorld(new THREE.Vector3(0, .5, -.5));
    return z => a.y + (b.y - a.y) * (z - a.z) / (b.z - a.z);
  };
  const south = plane('south');
  const north = plane('north');
  return z => z < layout.ridge ? north(z) : south(z);
}

function closeRoof(structure, roof, layout, eaves, walls, m) {
  const join = .035;
  const x = (layout.left + layout.right) / 2;
  const width = layout.right - layout.left;
  const top = group(roof, 'Continuous roof deck and framing');
  for (const edge of ['north', 'south']) {
    const end = layout[edge];
    const a = new THREE.Vector3(x, eaves(layout.ridge), layout.ridge);
    const b = new THREE.Vector3(x, eaves(end), end);
    const length = a.distanceTo(b);
    const angle = Math.atan((b.y - a.y) / (b.z - a.z));
    const mid = a.clone().lerp(b, .5);
    const normal = new THREE.Vector3(0, Math.cos(angle), -Math.sin(angle));
    const deck = block(top, 'Continuous boarded roof deck', [width, deckThickness, length + .010],
      mid.clone().addScaledVector(normal, deckThickness / 2).toArray(), m.oak);
    deck.rotation.x = -angle;
    const sign = edge === 'south' ? 1 : -1;
    const cover = roofSlope(top, m, edge, width, length - .13, {
      framing: false,
      columns: Math.round(width / bayWidth) * 2,
      rows: Math.round(Math.abs(end - layout.ridge) / bayWidth * 3),
    });
    cover.getObjectByName('Roof decking').removeFromParent();
    cover.position.copy(mid).addScaledVector(normal, .092);
    cover.position.z += sign * .064;
    cover.position.y += eaves(cover.position.z) - eaves(mid.z);
    cover.rotation.set(-Math.PI / 2 + Math.abs(angle), sign === 1 ? 0 : Math.PI, 0, 'YXZ');
    for (const endX of [layout.left, layout.right]) {
      const barge = block(top, 'Roof verge board', [.107, .145, length + .035],
        [endX, mid.y + .016, mid.z], m.oak, true);
      barge.rotation.x = -angle;
    }
    const cap = block(top, 'Folded ridge cap', [width + .03, .052, .194],
      [x, a.y + .112, layout.ridge + sign * .082], m[`${edge}Tones`][2], true);
    cap.rotation.x = -angle;
    const fascia = block(top, 'Continuous eave fascia', [width + .038, .145, .112],
      [x, b.y + .008, b.z], m.oak, true);
    fascia.rotation.x = -angle;
    const steps = Math.ceil(width / bayWidth);
    for (let i = 0; i <= steps; ++i) {
      const rafter = block(top, 'Exposed oak rafter', [.108, .146, length - .040],
        [layout.left + i * width / steps, mid.y - .067, mid.z], m.oak, true);
      rafter.rotation.x = -angle;
    }
  }
  block(top, 'Ridge beam', [width - .06, .155, .175], [x, eaves(layout.ridge) - .042, layout.ridge], m.oak, true);

  const frame = group(structure, 'Closed upper structure');
  const zCenter = (walls.north + walls.south) / 2;
  const xCenter = (walls.left + walls.right) / 2;
  // The cover overlaps the roof and wall by a small amount so there is no grazing light gap.
  for (const z of [walls.north, walls.south]) {
    const h = eaves(z) - walls.top + join;
    block(frame, 'Solid eave infill', [walls.right - walls.left, h, .178],
      [xCenter, walls.top + h / 2 - .014, z], m.lime);
    block(frame, 'Upper wall plate', [walls.right - walls.left + .11, .151, .234],
      [xCenter, walls.top + .018, z], m.oak, true);
    const count = Math.round((walls.right - walls.left) / bayWidth);
    for (let i = 0; i <= count; i++) {
      block(frame, 'Eave infill stud', [.105, h + .01, .211],
        [walls.left + i * (walls.right - walls.left) / count, walls.top + h / 2 - .014, z], m.oak, true);
    }
  }

  for (const end of [walls.left, walls.right]) {
    const local = z => zCenter - z;
    const bottom = walls.top - .032;
    const height = z => eaves(z) - bottom + join;
    const facePoints = [[local(walls.south), 0], [local(walls.north), 0],
      [local(walls.north), height(walls.north)], [local(layout.ridge), height(layout.ridge)],
      [local(walls.south), height(walls.south)]];
    surface(frame, 'Solid end gable', facePoints, .19, m.lime, [end, bottom, zCenter], Math.PI / 2);
    block(frame, 'Gable tie beam', [.257, .175, walls.south - walls.north + .10],
      [end, walls.top + .035, zCenter], m.oak, true);
    const run = 2 * Math.round((walls.south - walls.north) / (2 * bayWidth));
    for (let i = 0; i <= run; i++) {
      const z = THREE.MathUtils.lerp(walls.north, walls.south, i / run);
      const h = height(z);
      const studWidth = i === run / 2 ? .152 : i === 0 || i === run ? .121 : .106;
      block(frame, 'Gable upright', [.234, h - .09, studWidth],
        [end, bottom + h / 2, z], m.oak, true);
    }
    for (const z of [walls.north, walls.south]) {
      const dz = z - layout.ridge;
      const dy = height(z) - height(layout.ridge);
      const rake = block(frame, 'Raking gable timber', [.254, .138, Math.hypot(dz, dy) + .050],
        [end, bottom + (height(z) + height(layout.ridge)) / 2 - .052, (z + layout.ridge) / 2], m.oak, true);
      rake.rotation.x = -Math.atan(dy / dz);
    }
  }
}

function mirrorEntranceElevation(structure, frontX, centerY, materials) {
  const front = new Map(structure.children.flatMap(part => {
    const { x, y, z } = part.userData;
    const face = part.children.find(child => child.name === 'y edge');
    return x === frontX && (z === 5 || z === 25) && face ? [[`${y}/${z}`, face]] : [];
  }));
  for (const [key, face] of front) {
    const [y, z] = key.split('/').map(Number);
    if (y <= centerY) continue;
    const original = front.get(`${2 * centerY - y}/${z}`);
    if (!original) continue;
    const reflected = original.clone();
    reflected.scale.x *= -1;
    face.parent.add(reflected);
    face.removeFromParent();
  }
  const centralWindow = front.get(`${centerY}/25`);
  if (centralWindow) {
    centralWindow.clear();
    mapCasement(centralWindow, 'y', materials, true);
  }
}

function updateBakedGeometry(geometry, node) {
  weatherSurface(geometry, node);
  // Negative mesh transforms normally reverse the front face at draw time.
  // The batched vertices already contain the transform, so reverse their winding here.
  if (node.matrixWorld.determinant() < 0) {
    for (const attribute of Object.values(geometry.attributes)) {
      const { array, itemSize, count } = attribute;
      for (let i = 0; i < count; i += 3) {
        for (let axis = 0; axis < itemSize; axis++) {
          const a = (i + 1) * itemSize + axis;
          const b = a + itemSize;
          const value = array[a];
          array[a] = array[b];
          array[b] = value;
        }
      }
    }
  }
  applyPbrUVs(geometry, node);
}

function finishWallTops(structure, data, m) {
  const coping = m.lime.clone();
  coping.name = 'Worn cream lime coping';
  coping.color.set('#fff0cc');
  const capping = m.oak.clone();
  capping.name = 'Rubbed pale oak wall caps';
  capping.color.set('#ac825c');
  for (const part of structure.children) {
    const { graphic, z } = part.userData;
    if (!graphic) continue;
    const { kind, axis, height } = data.graphics[graphic];
    if (axis === 'point') continue;
    if (z === 5 && kind.startsWith('masonry')) {
      for (const wall of part.children) {
        const ledge = block(wall, 'Hand-cut lime coping ledge', [bayWidth, .055, .246],
          [0, height * .126 - .033, 0], coping);
        ledge.userData.flushWall = true;
      }
    } else if (z === 25 && (kind.startsWith('timber') || kind.startsWith('brace') || kind === 'casement')) {
      for (const wall of part.children) {
        const rails = wall.children.filter(child => child.getObjectByName('Upper oak rail'));
        for (const bay of rails) {
          const rail = bay.getObjectByName('Upper oak rail');
          block(rail.parent, 'Segmented rubbed wall capping rail', [bayWidth - .027, .039, .264],
            [0, rail.position.y + .066, 0], capping, true);
        }
      }
    }
  }
}

function stairFaceMaterials(m) {
  const faces = new Map();
  for (const source of [...m.tread, ...m.huedTread]) {
    const surface = source.clone();
    surface.name = `${source.name} · worn interior top`;
    surface.color.multiplyScalar(1.21);
    surface.userData.interiorTread = true;
    faces.set(source, surface);
  }
  for (const source of [m.riser, m.huedRiser]) {
    const surface = source.clone();
    surface.name = `${source.name} · dark interior riser`;
    surface.color.multiplyScalar(.59);
    faces.set(source, surface);
  }
  return faces;
}

function staggerInteriorStairJoints(part, m, stairFaces) {
  const steps = part.children.filter(mesh => mesh.name === 'Stone tread bevel');
  for (const stone of part.children) {
    stone.material = stairFaces.get(stone.material) ?? stone.material;
  }
  if (!steps.length) return;
  const tones = part.userData.hue ? m.huedTread : m.tread;
  for (const [index, tread] of steps.entries()) {
    const [width, height, depth] = tread.scale.toArray();
    // The broad cap in each straight stair tile is made from two dressed blocks.
    if (width < bayWidth * .9) continue;
    const left = width * (index % 2 ? .45 : .56);
    const x = tread.position.x - width / 2;
    const segments = [left, width - left];
    for (const [i, length] of segments.entries()) {
      const start = i === 0 ? x : x + left;
      const tone = i === 0 ? tread.material : stairFaces.get(tones[(index + 1) % tones.length]);
      block(part, 'Stone tread cap with staggered joint', [length - .025, height, depth],
        [start + length / 2, tread.position.y, tread.position.z + i * .008], tone, true);
    }
    tread.removeFromParent();
  }
}

function completeJoinery({ data, structure, roof, materials: m }, saveAlternate) {
  const originalLayout = roofLayout(data);
  const originalEaves = topsAtRoof(roof, originalLayout);
  const upper = data.instances.filter(p => p.z === 25 && data.graphics[p.graphic].kind.startsWith('timber'));
  const xEdges = upper.filter(p => ['y', 'xy'].includes(data.graphics[p.graphic].axis)).map(p => p.x);
  const zEdges = upper.filter(p => ['x', 'xy'].includes(data.graphics[p.graphic].axis)).map(p => p.y);
  const p = (x, y, z) => mapPoint(x, y, z, data.origin);
  const leftX = Math.min(...xEdges);
  const rightX = Math.max(...xEdges);
  const walls = {
    left: p(leftX, 0, 0).x + half,
    right: p(rightX, 0, 0).x + half,
    north: p(0, Math.min(...zEdges), 0).z + half,
    south: p(0, Math.max(...zEdges), 0).z + half,
    top: p(0, 0, 45).y,
    belt: p(0, 0, 25).y,
  };

  const floors = new Set(data.instances.filter(p => data.graphics[p.graphic].kind === 'floor')
    .map(p => `${p.x}/${p.y}/${p.z}`));
  const subfloors = [];
  const stairFaces = stairFaceMaterials(m);
  for (const part of structure.children) {
    const { graphic, x, y, z } = part.userData;
    const kind = data.graphics[graphic].kind;
    const overlappingFrontReturn = kind.startsWith('masonry') && z === 0
      && x === rightX && data.graphics[graphic].axis === 'x'
      && Math.abs(part.position.z + half - walls.north) < .001;
    // The north return repeats above the plinth; its buried copy protrudes into the front elevation.
    if (kind === 'gable-fill' || overlappingFrontReturn) {
      saveAlternate?.(part);
      part.clear();
    }
    if (kind === 'footing' && floors.has(`${x}/${y}/${z + 5}`)) {
      // Legacy statics have stone tops and floorboards at the very same height.
      for (const stone of part.children) {
        const trim = .077;
        stone.position.y -= trim / 2;
        stone.scale.y -= trim;
      }
    }
    if (kind === 'stairs' && graphic === '0752' && x > leftX && x <= rightX) {
      staggerInteriorStairJoints(part, m, stairFaces);
    }
    if (kind === 'stairs' && x === rightX + 1 && z === 0) {
      for (const stone of part.children) stone.userData.entranceTread = stone.name === 'Stone tread bevel';
    }
    if (kind === 'floor') subfloors.push(part);
  }
  for (const floor of subfloors) {
    block(floor, 'Timber subfloor below separated boards', [bayWidth, .113, bayWidth],
      [0, -.128, 0], m.oak);
  }
  const entry = data.instances.find(p => p.graphic === '0752' && p.x === rightX + 1 && p.z === 0);
  const axisY = entry?.y ?? data.origin[1];
  const axis = p(0, axisY, 0).z;
  const halfSpan = (originalLayout.south - originalLayout.north) / 2;
  const layout = { ...originalLayout, ridge: axis, north: axis - halfSpan, south: axis + halfSpan };
  const ridgeHeight = originalEaves(originalLayout.ridge);
  const eaveHeight = (originalEaves(originalLayout.north) + originalEaves(originalLayout.south)) / 2;
  const eaves = z => ridgeHeight - Math.abs(z - axis) / halfSpan * (ridgeHeight - eaveHeight);
  roof.userData.frontAxis = axis;
  for (const part of roof.children) {
    saveAlternate?.(part);
    part.clear();
  }
  mirrorEntranceElevation(structure, rightX, axisY, m);
  finishWallTops(structure, data, m);
  closeRoof(structure, roof, layout, eaves, walls, m);

  const belt = group(structure, 'Continuous floor edge and doorway');
  const xCenter = (walls.left + walls.right) / 2;
  const zCenter = (walls.north + walls.south) / 2;
  for (const z of [walls.north, walls.south]) {
    block(belt, 'Continuous long wall rim beam', [walls.right - walls.left + .17, .186, .223],
      [xCenter, walls.belt - .046, z], m.oak, true);
  }
  for (const x of [walls.left, walls.right]) {
    block(belt, 'Continuous end wall rim beam', [.223, .186, walls.south - walls.north + .17],
      [x, walls.belt - .046, zCenter], m.oak, true);
  }
  if (entry) {
    const door = doorUnit(belt, m, { exterior: true });
    door.userData.wallTile = true;
    door.position.copy(p(rightX, entry.y, 5));
    door.position.x += half;
    door.rotation.y = Math.PI / 2;
    const header = block(door, 'Doorway plaster above lintel', [bayWidth, .411, .21], [0, 2.22, 0], m.lime);
    header.userData.flushWall = true;
    for (const side of [-1, 1]) {
      const returnStone = block(door, 'Flush masonry return behind doorway jamb', [.070, 2.025, .21],
        [side * (half - .035), 1.0125, 0], m.lime);
      returnStone.userData.flushWall = true;
    }
  }
}

export function buildPbrBuilding(data, materials, furnish, { assemble, saveAlternate } = {}) {
  const prepare = layout => {
    completeJoinery(layout, saveAlternate);
    return furnish?.(layout);
  };
  const building = buildMapModel(data, materials, { prepare, mapGeometry: updateBakedGeometry, wallTiles: true, assemble });
  return { ...building, frontAxis: building.source[1].userData.frontAxis };
}
