import * as THREE from 'three';
import { bayWidth, block, wallBay, wallHeight } from './components.mjs';

const half = bayWidth / 2;

export function mapCasement(parent, axis, materials, centered = false) {
  // 0156 has the exposed bay-end timber on the right of the rectified face.
  // 0157 puts it on the opposite edge. The sash sits against the other edge.
  const side = axis === 'x' ? 1 : -1;
  const offset = centered ? 0 : -side * bayWidth * .083;
  const bottom = wallHeight * .122;
  const profile = {
    opening: bayWidth * .72,
    offset,
    bottom,
    top: wallHeight * .635,
    columns: 4,
    rows: 3,
    frame: .073,
    headRail: .080,
    bottomRail: .200,
    frameMaterial: materials.sashWood,
    bar: .037,
    barDepth: .061,
    barZ: .062,
    paneDepth: .063,
    sillWidth: bayWidth * .80,
    sillDepth: .204,
    sillHeight: .062,
    sillZ: .003,
    sillMaterial: materials.sashWood,
  };
  const bay = wallBay(parent, 'window-wall', materials, 0, 'none', profile);
  const postWidth = bayWidth * (centered ? .090 : .145);
  for (const edge of centered ? [-1, 1] : [side]) {
    const postX = edge * (half - postWidth / 2);
    block(bay, 'Full-height window bay stile', [postWidth, wallHeight - .035, .252],
      [postX, wallHeight / 2, 0], materials.sashWood, true);
    for (const face of [-1, 1]) {
      const inner = postX - edge * postWidth * .38;
      block(bay, 'Beveled stile edge', [.025, wallHeight - .28, .038],
        [inner, wallHeight / 2, face * .131], materials.mouldingOak, true);
    }
  }
  for (const face of [-1, 1]) {
    block(bay, 'Pale bevel below glazing', [profile.opening - .045, .108, .035],
      [offset, bottom + .119, face * .124], materials.windowApron, true);
    block(bay, 'Dark bottom sash rail', [profile.opening + .037, .037, .063],
      [offset, bottom + .185, face * .095], materials.sashWood, true);
    block(bay, 'Beveled wood sill lip', [profile.sillWidth, .032, .060],
      [offset, bottom + .060, face * .109], materials.mouldingOak, true);
    block(bay, 'Wood head bevel', [profile.opening + .033, .039, .056],
      [offset, profile.top - .048, face * .121], materials.mouldingOak, true);
  }
  return bay;
}

function arch(cx, radius, bottom, spring, rise, z) {
  const points = [[cx - radius, bottom, z], [cx + radius, bottom, z]];
  for (let index = 0; index <= 10; index++) {
    const theta = Math.PI * index / 10;
    points.push([cx + Math.cos(theta) * radius, spring + Math.sin(theta) * rise, z]);
  }
  return points;
}

function wallFace(parent, rectangle, opening, z, material, flush) {
  const vectors = points => points.map(([x, y]) => new THREE.Vector2(x, y));
  const shape = new THREE.Shape(vectors(rectangle));
  shape.holes.push(new THREE.Path(vectors(opening)));
  const geometry = new THREE.ShapeGeometry(shape);
  geometry.translate(0, 0, z);
  if (z < 0) {
    const index = geometry.index;
    for (let i = 0; i < index.count; i += 3) {
      const second = index.getX(i + 1);
      index.setX(i + 1, index.getX(i + 2));
      index.setX(i + 2, second);
    }
    geometry.computeVertexNormals();
  }
  const uv = geometry.getAttribute('uv');
  for (let i = 0; i < uv.count; i++) {
    uv.setXY(i, uv.getX(i) / bayWidth + .5, uv.getY(i) / rectangle[2][1]);
  }
  const face = new THREE.Mesh(geometry, material);
  face.name = 'Plaster wall around arched opening';
  face.userData.flushWall = flush;
  parent.add(face);
}

function reveal(parent, outer, throat, forward, material, sillMaterial = material, flush = false) {
  const order = forward ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2];
  const coords = [[0, 0], [1, 0], [1, 1], [0, 1]];
  const splitSill = sillMaterial !== material;
  const sections = splitSill ? [
    { indices: [0], material: sillMaterial, name: 'Sloping pale stone sill' },
    { indices: outer.slice(1).map((_, index) => index + 1), material, name: 'Splayed stone reveal' },
  ] : [{ indices: outer.map((_, index) => index), material, name: 'Plaster wall edges' }];
  for (const section of sections) {
    const positions = [];
    const uvs = [];
    for (const index of section.indices) {
      const next = (index + 1) % outer.length;
      const corners = [outer[index], outer[next], throat[next], throat[index]];
      for (const point of order) {
        positions.push(...corners[point]);
        uvs.push(...coords[point]);
      }
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    geometry.computeVertexNormals();
    const mesh = new THREE.Mesh(geometry, section.material);
    mesh.name = section.name;
    mesh.userData.flushWall = flush;
    parent.add(mesh);
  }
}

export function archedBay(parent, materials, height, axis, flush = false) {
  const cx = bayWidth * (axis === 'x' ? -.045 : .045);
  const rectangle = [[-half, 0], [half, 0], [half, height], [-half, height]];
  const depth = flush ? .105 : .145;
  const throat = flush
    ? arch(cx, bayWidth * .181, height * .394, height * .677, height * .091, 0)
    : arch(cx, bayWidth * .155, height * .475, height * .677, height * .076, 0);
  for (const sign of [-1, 1]) {
    const z = sign * depth;
    const opening = arch(cx, bayWidth * .251, height * .356, height * .675, height * .132, z);
    wallFace(parent, rectangle, opening, z, materials.lime, flush);
    reveal(parent, opening, throat, sign > 0, materials.revealStone, materials.paleSill, flush);
    block(parent, 'Pale projecting stone sill', [bayWidth * .49, .070, .138],
      [cx, height * .356 - .022, sign * (depth + .018)], materials.paleSill, true);
  }
  const edge = z => rectangle.map(([x, y]) => [x, y, z]);
  reveal(parent, edge(depth), edge(-depth), false, materials.lime, materials.lime, flush);
}

export function wallQuoins(parent, kind, materials, height, graphic, reference = false) {
  const right = kind === 'masonry-right';
  const wide = graphic === '0200' || graphic === '0201' || graphic === '01FF';
  const courses = reference ? 6 : 5;
  for (let course = 0; course < courses; course++) {
    const extended = (course + (right ? 1 : 0)) % 2 === 0;
    const fraction = (wide ? .46 : .36) + (extended ? .13 : 0);
    const width = bayWidth * fraction;
    const profile = materials.quoinTones[(course + (right ? 0 : 1)) % 3];
    block(parent, 'Bonded sandstone edge block', [width, height / courses - .016, reference ? .302 : .278],
      [(right ? 1 : -1) * (half - width / 2), height * (course + .5) / courses, .013], profile, true);
  }
}

export function stoneStairs(parent, p, materials, height) {
  parent.rotation.y = Math.PI / 2;
  const straight = p.graphic === '0752';
  const run = bayWidth / 3;
  const tones = p.hue ? materials.huedTread : materials.tread;
  const riser = p.hue ? materials.huedRiser : materials.riser;
  for (let row = 0; row < 3; row++) {
    const columns = straight ? (row === 0 ? 1 : 2) : 3;
    const width = bayWidth / columns;
    for (let col = 0; col < columns; col++) {
      // The flanking pieces descend both forward and laterally away from the center stair.
      const fromInnerEdge = p.graphic === '0756' ? columns - col - 1 : col;
      const level = 3 - (straight ? row : Math.max(row, fromInnerEdge));
      const h = height * level / 3;
      const tone = tones[(row + col) % tones.length];
      const x = (col - (columns - 1) / 2) * width;
      const z = (row - 1) * run;
      const rim = Math.min(.073, h * .38);
      block(parent, 'Stone tread bevel', [width - .016, rim, run - .016],
        [x, h - rim / 2, z], tone, true);
      block(parent, 'Shadowed stone riser', [width - .025, h - rim, run - .024],
        [x, (h - rim) / 2, z - .002], riser, true);
    }
  }
}
