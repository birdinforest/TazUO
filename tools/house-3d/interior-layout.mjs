import * as THREE from 'three';
import { bayWidth, block, doorUnit, group } from './components.mjs';
import { mapPoint } from './map-building.mjs';
import {
  book, bookcase, candelabrum, chair, chest, desk, displayCrystal, drawers, fourPosterBed, globe, outdoorBrazier, pot, shopCounter, shopSign, solid, wand,
} from './interior-objects.mjs';

export function interiorTexturePath(key, role, size) {
  const root = './assets/map-building/interior';
  if (key.endsWith('-rug')) return `${root}/${key}${role === 'color' ? '' : '-' + role}.webp`;
  return `${root}/surfaces/${size / 1024}k/${key}-${role}.webp`;
}

export async function loadInteriorTextures(anisotropy, size) {
  const loader = new THREE.TextureLoader();
  async function load(key, role, path) {
    const texture = await loader.loadAsync(path);
    texture.name = `${key}-${role}`;
    texture.anisotropy = Math.min(16, anisotropy);
    if (role === 'color') texture.colorSpace = THREE.SRGBColorSpace;
    return [texture.name, texture];
  }
  const surfaces = ['blue-rug', 'red-rug', 'brocade', 'woven-linen', 'cast-metal', 'hide-paper'];
  const maps = surfaces.flatMap(key => ['color', 'normal', 'orm'].map(role =>
    load(key, role, interiorTexturePath(key, role, size))));
  const landscapes = ['woodland', 'river'].map(key =>
    load(key, 'color', `./assets/map-building/interior/${key}.webp`));
  return Object.fromEntries(await Promise.all([...maps, ...landscapes]));
}

export const layerNames = {
  ground: 'G · Ground structure',
  upper: '1 · Upper structure',
  groundObjects: 'G · Library and shop furnishings',
  upperObjects: '1 · Study and bedchamber furnishings',
  exterior: 'Exterior sign and brazier',
  attic: 'Gables and eave infill',
};

function materialsForInterior(base, textures) {
  const material = (name, color, roughness = .74, other = {}) =>
    new THREE.MeshStandardMaterial({ name, color, roughness, ...other });
  function tinted(source, name, color) {
    const m = source.clone();
    m.name = name;
    m.color.set(color);
    return m;
  }
  function mapped(name, key, color, options = {}) {
    const orm = textures[`${key}-orm`];
    return material(name, color, 1, {
      map: textures[`${key}-color`], normalMap: textures[`${key}-normal`],
      aoMap: orm, roughnessMap: orm, aoMapIntensity: .68,
      userData: { wear: key === 'cast-metal' ? 'metal' : key === 'hide-paper' ? 'paper' : 'cloth' }, ...options,
    });
  }
  const cloth = (key, color) => mapped(key, key, color, { side: THREE.DoubleSide });
  const metal = (name, color, options = {}) => mapped(name, 'cast-metal', color,
    { metalness: 1, metalnessMap: textures['cast-metal-orm'], ...options });
  return {
    ...base,
    honeyOak: tinted(base.oak, 'Darkened old oak furniture', '#a77d52'),
    honeyLight: tinted(base.oak, 'Rubbed edges in old oak', '#c19561'),
    worktop: tinted(base.oak, 'Worn honey oak worktops', '#c9a06c'),
    studyOak: tinted(base.oak, 'Golden old oak on furniture', '#c6a369'),
    redOak: tinted(base.oak, 'Aged reddish cabinet', '#8f5943'),
    darkOak: tinted(base.oak, 'Dark oak joinery', '#624633'),
    bindings: ['#743f38', '#345851', '#3a4957', '#505c38', '#947d55', '#514151', '#90654f'].map((color, n) =>
      mapped(`Dyed book leather ${n + 1}`, 'hide-paper', color)),
    gilt: metal('Worn gilding', '#bc984f'),
    brass: metal('Cast brass with patina', '#b58e44'),
    standBrass: metal('Warm ochre candelabrum brass', '#c9a842', { metalness: .66, roughness: .86 }),
    rimBrass: metal('Rubbed yellow-brass candelabrum rims', '#e1c269', { metalness: .61, roughness: .72 }),
    chestBrass: metal('Aged yellow-gold chest brass', '#d4ae42'),
    brightBrass: metal('Polished edges of brass fittings', '#ffe093', { metalness: .63, roughness: .81 }),
    wandSteel: metal('Blued silver wand steel', '#bfcfe2', { metalness: .61, roughness: .75 }),
    blackIron: metal('Blackened wrought iron', '#454947'),
    bedChestIron: metal('Satin charcoal steel of black-gold chest', '#444d56', { metalness: .66, roughness: .64 }),
    drawerPull: metal('Dark antique brass drawer pull', '#5a432c', { metalness: .55, roughness: .81 }),
    bedLinen: mapped('Cool ivory bed linen', 'woven-linen', '#f9f7ed', { side: THREE.DoubleSide }),
    coverlet: mapped('Slate-blue speckled bed coverlet', 'brocade', '#9ba9ac', { side: THREE.DoubleSide }),
    candleWax: material('Ivory candelabrum wax', '#fff2cf', .84, { userData: { wear: 'clay' } }),
    flameGradient: new THREE.MeshBasicMaterial({
      name: 'Orange-gold candelabrum flame', vertexColors: true, toneMapped: false,
    }),

    seat: mapped('Woven grey chair seat', 'woven-linen', '#919796'),
    paper: mapped('Parchment', 'hide-paper', '#efe4c2'),
    pageIvory: mapped('Light ivory manuscript paper', 'hide-paper', '#fff2ce'),
    scrollRibbon: mapped('Indigo scroll ribbon', 'woven-linen', '#405daa'),
    paleOrb: new THREE.MeshPhysicalMaterial({ name: 'Pale silver-blue crystal sphere', color: '#bad5df',
      roughness: .19, clearcoat: .72, clearcoatRoughness: .11, emissive: '#617784', emissiveIntensity: .12 }),
    studyOrb: new THREE.MeshPhysicalMaterial({ name: 'Blue-violet crystal sphere', color: '#7c91ce',
      roughness: .19, clearcoat: .72, clearcoatRoughness: .11, emissive: '#505bab', emissiveIntensity: .22 }),
    ink: material('Old ink marks', '#63543b', .92),
    aqua: material('Teal polished crystal', '#5aa8ae', .25, { emissive: '#285c70', emissiveIntensity: .28 }),
    crystal: material('Blue polished crystal', '#7e9dce', .23, { emissive: '#5b83c9', emissiveIntensity: .32 }),
    displayGlass: new THREE.MeshPhysicalMaterial({
      name: 'Pale blue crystal bell glass', color: '#b6def5', roughness: .16, clearcoat: .7, clearcoatRoughness: .15,
      opacity: .245, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    }),
    glassRim: new THREE.MeshBasicMaterial({
      name: 'Silver blue highlights of the bell', color: '#d0edff', transparent: true, opacity: .66,
      depthWrite: false, side: THREE.DoubleSide,
    }),
    displayCrystal: material('Azure display crystal', '#39bce7', .22, { emissive: '#1367ab', emissiveIntensity: .59 }),
    displayGold: material('Golden crystal accent', '#f4ce54', .27, { emissive: '#a95d16', emissiveIntensity: .36 }),
    displayCrimson: mapped('Crimson crystal display textile', 'woven-linen', '#b84942'),
    signIron: metal('Blue-black forged bracket iron', '#354451', { metalness: .60, roughness: .73 }),
    signIvory: material('Faded pale enamel of guild star', '#dedbea', .83),
    brazierRim: metal('Heat-darkened rounded brazier rim', '#746659', { metalness: .56, roughness: .77 }),
    emberOrange: new THREE.MeshBasicMaterial({ name: 'Burning orange charcoal', color: '#fb6e18', toneMapped: false }),
    emberGold: new THREE.MeshBasicMaterial({ name: 'Golden hot charcoal face', color: '#ffc13a', toneMapped: false }),
    potClay: material('Golden amber clay flower pot', '#c28b39', .78, { normalMap: base.quoin.normalMap,
      normalScale: new THREE.Vector2(.22, .22), userData: { wear: 'clay' } }),
    potRim: material('Ochre rolled ceramic rim', '#d39e4b', .71, { userData: { wear: 'clay' } }),
    soil: material('Plant soil', '#4b332a', .98),
    stem: material('Plant stems', '#53613c', .85),
    leaves: ['#4c7931', '#315c2e', '#699c43'].map(color => material('Pointed folded leaves', color, .83,
      { side: THREE.DoubleSide })),
    blossom: material('Deep purple flower buds', '#793d80', .74),
    blossomTip: material('Lilac flower petal highlights', '#b26da6', .69),
    greenStand: mapped('Worn green painted metal', 'cast-metal', '#426629'),
    blueRug: cloth('blue-rug', '#fffaf2'),
    redRug: cloth('red-rug', '#fff8ec'),
    blueFringe: material('Blue woven fringe', '#304a67', .98),
    redFringe: material('Red woven fringe', '#6f3426', .98),
    goldPaint: mapped('Worn gold sign paint', 'cast-metal', '#b89a62'),
    bluePaint: tinted(base.oak, 'Weathered navy oak sign', '#435b8b'),
    landscapes: ['woodland', 'river'].map(key => material(`${key} oil landscape`, '#fff5e1', .85, { map: textures[`${key}-color`] })),
  };
}

function rug(parent, m, blue) {
  const width = bayWidth * (blue ? 3.25 : 3.20);
  const depth = bayWidth * (blue ? 5.15 : 5.00);
  const weave = new THREE.PlaneGeometry(width, depth, 30, 42);
  const surface = weave.attributes.position;
  for (let i = 0; i < surface.count; i++) {
    const x = surface.getX(i), y = surface.getY(i);
    const edge = THREE.MathUtils.smoothstep(Math.max(Math.abs(x) * 2 / width, Math.abs(y) * 2 / depth), .75, 1);
    surface.setZ(i, .006 * Math.sin(3 * x - 2 * y) + edge * (.010 + .011 * Math.sin(9 * x + 7 * y)));
  }
  weave.computeVertexNormals();
  const mesh = new THREE.Mesh(weave, blue ? m.blueRug : m.redRug);
  mesh.name = 'Woven rug with irregular stretched hem';
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = .017;
  parent.add(mesh);
  for (const end of [true, false]) {
    const span = end ? width : depth;
    const edge = (end ? depth : width) / 2;
    const count = Math.round(span / (blue ? .049 : .057));
    for (const side of [-1, 1]) {
      for (let i = 0; i < count; i++) {
        const across = span * ((i + .5) / count - .5);
        const corner = Math.abs(across) > span / 2 - .23;
        const h = (blue ? .095 : corner ? .105 : .043) + (i * 13 % 11) * .004;
        const outward = side * (edge + h * .38);
        const fringe = block(parent, 'Individual knotted rug fringe',
          end ? [.024, .014, h] : [h, .014, .024],
          [end ? across : outward, .014 + (i % 3) * .0015, end ? outward : across],
          blue ? m.blueFringe : m.redFringe);
        fringe.rotation.y = .095 * ((i * 7 % 5) - 2) + side * (blue ? .11 : .07);
        fringe.rotation.x = .055 * ((i * 3 % 4) - 1.5);
      }
    }
  }
}

function painting(parent, m, index) {
  const width = .53;
  const height = .73;
  const canvas = new THREE.Mesh(new THREE.PlaneGeometry(width, height), m.landscapes[index]);
  canvas.name = 'Original framed landscape';
  canvas.position.z = .028;
  parent.add(canvas);

  const rectangle = (path, w, h) => {
    path.moveTo(-w / 2, -h / 2);
    path.lineTo(-w / 2, h / 2);
    path.lineTo(w / 2, h / 2);
    path.lineTo(w / 2, -h / 2);
    path.closePath();
    return path;
  };
  for (const [name, border, inner, depth, z, bevel, material] of [
    ['Raised dark wood picture frame', .070, .006, .045, .014, .008, m.redOak],
    ['Fine ochre liner inside picture frame', .015, .006, .015, .058, .004, m.honeyLight],
  ]) {
    const outline = rectangle(new THREE.Shape(), width + border * 2, height + border * 2);
    outline.holes.push(rectangle(new THREE.Path(), width - inner * 2, height - inner * 2));
    const profile = new THREE.ExtrudeGeometry(outline, {
      depth, bevelEnabled: true, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 1, curveSegments: 1,
    });
    const molding = new THREE.Mesh(profile, material);
    molding.name = name;
    molding.position.z = z;
    parent.add(molding);
  }
}

function scroll(parent, m) {
  solid(parent, 'Visible parchment tail under roll', [.35, .016, .28], [0, .021, -.05], m.pageIvory);
  const roll = new THREE.Mesh(new THREE.CylinderGeometry(.052, .047, .49, 18), m.paper);
  roll.name = 'Parchment scroll cylinder';
  roll.rotation.z = Math.PI / 2;
  roll.position.set(0, .060, .049);
  parent.add(roll);

  for (const x of [-.247, .247]) {
    const spiral = new THREE.Mesh(new THREE.TorusGeometry(.029, .0045, 6, 16, Math.PI * 1.65), m.ink);
    spiral.name = 'Visible rolled-paper curl';
    spiral.rotation.y = Math.PI / 2;
    spiral.position.set(x, .06, .049);
    parent.add(spiral);
  }
  const tie = new THREE.Mesh(new THREE.CylinderGeometry(.054, .054, .049, 18), m.scrollRibbon);
  tie.name = 'Indigo ribbon circling parchment';
  tie.rotation.z = Math.PI / 2;
  tie.position.set(.022, .060, .049);
  parent.add(tie);
  for (const side of [-1, 1]) {
    const tail = solid(parent, 'Indigo ribbon tail', [.027, .011, .136],
      [.022 + side * .044, .024, -.052], m.scrollRibbon);
    tail.rotation.y = side * .37;
  }
  for (const [i, width] of [.095, .137, .078].entries()) {
    block(parent, 'Handwritten scroll marks', [width, .0025, .006],
      [-.080, .030, -.145 + i * .026], m.ink);
  }
}

function buildFurnishings(ground, upper, exterior, data, m) {
  // Coordinates below are offsets from the first interior floor tile (6907,225).
  const location = (x, y, level) => mapPoint(6907 + x, 225 + y, level, data.origin).toArray();
  function place(parent, name, x, y, level, yaw = 0) {
    const object = group(parent, name, location(x, y, level));
    object.rotation.y = yaw;
    return object;
  }
  const turn = Math.PI / 2;
  for (const [parent, level, north, west] of [
    [ground, 5, [1, 2, 3], [1, 2]],
    [upper, 25, [2, 3, 4, 11, 12, 13], []],
  ]) {
    for (const [i, x] of north.entries()) bookcase(place(parent, 'North-wall bookcase', x, -.26, level), m, i % 3, parent === ground);
    for (const [i, z] of west.entries()) bookcase(place(parent, 'West-wall bookcase', -.24, z, level, turn), m, i % 3, parent === ground);
  }
  for (const [parent, level, points] of [
    [ground, 5, [[0, 0], [0, 5], [6, 4], [14, 0], [14, 7]]],
    [upper, 25, [[0, 0], [0, 7], [7, 7], [10, 0], [14, 0], [14, 7]]],
  ]) {
    for (const [i, [x, z]] of points.entries()) {
      const light = place(parent, 'Brass three-branch standing candelabrum',
        x + (x === 0 ? -.05 : 0), z + (z === 0 ? -.15 : .01), level, .68 + (i % 3 - 1) * .14);
      candelabrum(light, m);
    }
  }

  fourPosterBed(place(upper, 'Furnished four-poster bed', .46, 3.53, 25, turn), m);
  drawers(place(upper, 'Tall cabinet of four drawers', -.18, 1.02, 25, turn), m);
  chest(place(upper, 'Black domed treasure chest', -.12, 6.05, 25, turn), m, true);
  rug(place(upper, 'Blue fringed upstairs carpet', 3.5, 3.5, 25), m, true);
  desk(place(upper, 'Large study table', 8.5, 4.5, 25), m, 4.50, 2.10, .80, true);
  chair(place(upper, 'Padded study chair', 8.08, 3.15, 25), m, true);
  globe(place(upper, 'Study crystal ball', 7.12, 4.05, 31.36), m);
  const openBook = place(upper, 'Open study book', 8.01, 4.08, 31.36, -.24);
  openBook.scale.set(1.42, 1.12, 1.36);
  book(openBook, m, true, m.bindings[0]);
  const closedBook = place(upper, 'Closed study book', 8.97, 4.32, 31.36, .42);
  closedBook.scale.set(1.26, 1.05, 1.24);
  book(closedBook, m, false, m.bindings[5], true);
  scroll(place(upper, 'Unrolled study scroll', 9.87, 4.13, 31.36, -.24), m);
  wand(place(upper, 'Gold mounted study wand', 8.02, 4.94, 31.36, -.35), m, m.aqua, .72, 'cross');
  wand(place(upper, 'Silver-blue study wand', 9.9, 5.04, 31.36, -.21), m, m.crystal, .72, 'diamond');

  const innerDoor = place(ground, 'Open doorway to the back library', 3, 4.5, 5);
  const door = doorUnit(innerDoor, m);
  door.getObjectByName('Door leaf hinge').rotation.y = Math.PI * .48;
  block(innerDoor, 'Stone lintel above the library door', [bayWidth, .382, .204], [0, 2.204, 0], m.lime);
  desk(place(ground, 'Small library writing table', 3, 1, 5), m, .85, .73, .77);
  chair(place(ground, 'Open-backed library chair', 2.06, 1.04, 5, turn), m, false);
  const stack = place(ground, 'Stacked library books', 3.1, 2.13, 5);
  for (let i = 0; i < 4; ++i) {
    const layer = group(stack, 'Off-center stacked volume', [(i % 2) * .05, i * .095, -(i % 2) * .028]);
    layer.rotation.y = (i % 3 - 1) * .29;
    book(layer, m, false, m.bindings[3 + i % 3]);
  }
  desk(place(ground, 'Small wand table by partition', 6.04, 3.05, 5), m, .92, .71, .77);
  wand(place(ground, 'Wand on the small table', 6.04, 3.05, 11.15, -.35), m, m.aqua, .53);
  shopCounter(place(ground, 'Long shop counter', 9.00, 4.5, 5), m, .92, 4.58, .82);
  chest(place(ground, 'Compact brass-fitted counter chest', 9, 3.04, 11.54, turn), m, false);
  globe(place(ground, 'Counter crystal ball', 9.01, 5.97, 11.53), m, true);
  for (const [z, yaw, head, gem] of [
    [4.01, .25, 'ring', m.crystal],
    [4.77, .32, 'diamond', m.crystal],
    [5.2, .18, 'cross', m.aqua],
  ]) {
    wand(place(ground, 'Counter display wand', 9, z, 11.53, yaw), m, gem, .64, head);
  }
  rug(place(ground, 'Red fringed shop carpet', 11.38, 3.62, 5), m, false);
  pot(place(ground, 'Large flowering pot by open door', 1.0, 5.05, 5), m, 1.32, true);
  pot(place(ground, 'Potted plant by the stair foot', 11.02, .0, 5), m, 1.12);
  displayCrystal(place(ground, 'Teal crystal in a bell display', 11.92, .20, 5), m);
  painting(place(ground, 'Woodland picture on west wall', -.395, 6.04, 17, turn), m, 0);
  painting(place(ground, 'River picture beside the stairs', 8.02, 2.59, 18), m, 1);

  shopSign(place(exterior, 'Wrought iron shop sign outside entrance', 15.61, .67, 24), m);
  outdoorBrazier(place(exterior, 'Small outdoor brazier by the doorway', 16.09, 1.32, 0), m);
}

function replaceFloorboards(layer, data, m, level) {
  const floor = group(layer, 'Staggered longitudinal floorboards');
  const seams = new THREE.MeshStandardMaterial({ name: 'Dark oak between boards',
    color: '#1c130e', roughness: .97 });
  const tilesByRow = new Map();
  for (const part of layer.children) {
    const { x, y, z, graphic } = part.userData;
    if (z !== level || data.graphics[graphic]?.kind !== 'floor') continue;
    for (const child of [...part.children]) {
      if (child.name === 'Tongue and groove floor bay') child.removeFromParent();
    }
    if (!tilesByRow.has(y)) tilesByRow.set(y, []);
    tilesByRow.get(y).push(x);
  }
  const boardWidth = bayWidth / 5;
  for (const [row, tiles] of tilesByRow) {
    tiles.sort((a, b) => a - b);
    const runs = [];
    for (const x of tiles) {
      const last = runs.at(-1);
      if (last && last[1] + 1 === x) last[1] = x;
      else runs.push([x, x]);
    }
    for (const [first, last] of runs) {
      const start = mapPoint(first - .5, row, level, data.origin);
      const end = mapPoint(last + .5, row, level, data.origin).x;
      block(floor, 'Recessed backing below plank joints', [end - start.x, .043, bayWidth - .009],
        [(start.x + end) / 2, start.y - .055, start.z], seams);
      for (let lane = 0; lane < 5; lane++) {
        const z = start.z + (lane - 2) * boardWidth;
        let index = 0;
        let x = start.x;
        while (x < end - .012) {
          const seed = (row * 29 + first * 13 + lane * 17 + index * 19) % 17;
          const length = index === 0 ? .6 + seed * .13 : 2.13 + seed * .109;
          const next = Math.min(end, x + length);
          // The final short end is absorbed into the same board.
          const stop = end - next < .24 ? end : next;
          const tone = m.floorTones[(lane + seed % 3) % m.floorTones.length];
          block(floor, 'Staggered long wood plank', [stop - x - .023, .075, boardWidth - .038],
            [(x + stop) / 2, start.y - .0375, z], tone, true);
          x = stop;
          index++;
        }
      }
    }
  }
}

export function furnishHouse({ data, structure, roof, materials }, textures) {
  materials.lime.color.multiplyScalar(1.10);
  materials.sashWood.color.set('#7a5a43');
  materials.mouldingOak.color.set('#ae8962');
  const ground = group(null, layerNames.ground);
  const upper = group(null, layerNames.upper);
  const attic = group(null, layerNames.attic);
  const groundObjects = group(null, layerNames.groundObjects);
  const upperObjects = group(null, layerNames.upperObjects);
  const exterior = group(null, layerNames.exterior);
  for (const part of [...structure.children]) {
    if (part.name === 'Closed upper structure') {
      attic.add(part);
    } else if (part.name === 'Continuous floor edge and doorway') {
      for (const entry of [...part.children]) {
        (entry.name === 'Planked oak door' ? ground : upper).add(entry);
      }
    } else if (part.userData.z >= 25) {
      upper.add(part);
      if (data.graphics[part.userData.graphic].kind === 'rail') {
        const rail = part.getObjectByName('Balustrade top');
        rail.scale.y *= 1.5;
        rail.scale.z *= 1.38;
      }
    } else {
      ground.add(part);
    }
  }
  replaceFloorboards(ground, data, materials, 5);
  replaceFloorboards(upper, data, materials, 25);
  buildFurnishings(groundObjects, upperObjects, exterior, data, materialsForInterior(materials, textures));
  const frameParts = /\b(?:jamb|lintel|stud|stile|brace|mullion|crossbar|timber-post|bay edge|oak rail|rim beam|capping rail|window head|window sill|sash rail|sill lip|head bevel)\b/i;
  const frameMaterials = new Map();
  for (const layer of [ground, upper, groundObjects]) {
    layer.traverse(node => {
      if (node.isMesh && node.material.userData.uvGroup === 'wood' && frameParts.test(node.name)) {
        node.userData.wornFrame = true;
        const source = node.material;
        if (!frameMaterials.has(source)) {
          const frame = source.clone();
          frame.name = `${source.name} · worn timber edges`;
          frame.color.multiplyScalar(1.23);
          frameMaterials.set(source, frame);
        }
        node.material = frameMaterials.get(source);
      }
    });
  }
  return [ground, upper, attic, roof, groundObjects, upperObjects, exterior];
}
