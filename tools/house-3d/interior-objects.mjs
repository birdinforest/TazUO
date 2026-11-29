import * as THREE from 'three';
import { block, group } from './components.mjs';

const candleFlame = new THREE.LatheGeometry([
  [0, 0], [.012, .006], [.027, .031], [.026, .058], [.017, .085], [.008, .108], [0, .133],
].map(([r, y]) => new THREE.Vector2(r, y)), 12);
const flamePoints = candleFlame.attributes.position;
const flameColors = new Float32Array(flamePoints.count * 3);
const ember = new THREE.Color('#ef8d2a');
const brightFlame = new THREE.Color('#ffe27f');
const flameTip = new THREE.Color('#ed7a21');
const flameColor = new THREE.Color();
for (let i = 0; i < flamePoints.count; i++) {
  const y = flamePoints.getY(i);
  const bend = y / .133;
  flamePoints.setX(i, flamePoints.getX(i) + bend * bend * .026);
  if (y < .036) flameColor.lerpColors(ember, brightFlame, y / .036);
  else flameColor.lerpColors(brightFlame, flameTip, THREE.MathUtils.smoothstep(y, .048, .131));
  flameColor.toArray(flameColors, i * 3);
}
candleFlame.setAttribute('color', new THREE.BufferAttribute(flameColors, 3));
candleFlame.computeVertexNormals();
const pillowForm = new THREE.SphereGeometry(1, 24, 16);
const pillowPoints = pillowForm.attributes.position;
for (let i = 0; i < pillowPoints.count; i++) {
  const x = pillowPoints.getX(i);
  const z = pillowPoints.getZ(i);
  pillowPoints.setX(i, Math.sign(x) * Math.pow(Math.abs(x), .53));
  pillowPoints.setZ(i, Math.sign(z) * Math.pow(Math.abs(z), .57));
}
pillowForm.computeVertexNormals();
const polishedBall = new THREE.SphereGeometry(1, 32, 20);
const upright = new THREE.CylinderGeometry(1, 1, 1, 14);
const lowSphere = new THREE.SphereGeometry(1, 9, 6);
const taper = new THREE.CylinderGeometry(.58, 1, 1, 12);
const jewel = new THREE.OctahedronGeometry(1);
const peg = new THREE.CylinderGeometry(1, 1, 1, 7);

function mesh(parent, name, geometry, material, position, scale = [1, 1, 1]) {
  const instance = new THREE.Mesh(geometry, material);
  instance.name = name;
  instance.position.set(...position);
  instance.scale.set(...scale);
  parent.add(instance);
  return instance;
}

export function solid(parent, name, size, position, material) {
  return block(parent, name, size, position, material, true);
}

function joinedBoard(parent, name, size, position, material) {
  const board = solid(parent, name, size, position, material);
  board.userData.wornFurniture = true;
  return board;
}

function turned(parent, name, profile, material, position) {
  const geometry = new THREE.LatheGeometry(profile.map(([r, y]) => new THREE.Vector2(r, y)), 16);
  return mesh(parent, name, geometry, material, position);
}

function stem(parent, name, points, radius, material) {
  const curve = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p)));
  return mesh(parent, name, new THREE.TubeGeometry(curve, 9, radius, 6, false), material, [0, 0, 0]);
}

function oakPin(parent, position, axis, material) {
  const pin = mesh(parent, 'End grain of oak joinery pin', peg, material, position, [.021, .012, .021]);
  if (axis === 'z') pin.rotation.x = Math.PI / 2;
  if (axis === 'x') pin.rotation.z = Math.PI / 2;
}

export function bookcase(parent, m, variant, detailed = false) {
  const wood = variant ? m.redOak : m.honeyOak;
  const width = 1.12;
  const height = 1.72;
  const depth = .33;
  solid(parent, 'Recessed bookcase back', [width, height, .055], [0, height / 2, -.13], m.darkOak);
  const board = detailed ? joinedBoard : solid;
  for (const side of [-1, 1]) {
    board(parent, 'Library cabinet stile', [.079, height, depth + .03],
      [side * (width / 2 - .035), height / 2, 0], wood);
    if (detailed) {
      board(parent, 'Applied oak face stile', [.051, height - .165, .035],
        [side * (width / 2 - .040), height / 2 - .005, .199], wood);
      board(parent, 'Projecting cabinet foot', [.115, .112, .385],
        [side * (width / 2 - .055), .056, .012], m.darkOak);
    }
  }
  solid(parent, 'Recessed kick rail', [width - .06, .105, .10], [0, .051, .096], m.darkOak);
  solid(parent, 'Ogee crown ledge', [width + (detailed ? .014 : .070), .047, depth + .042], [0, height - .099, .012], wood);
  board(parent, 'Library crown', [width + (detailed ? .019 : .055), .091, depth + .062], [0, height - .038, .007], m.worktop);
  if (detailed) {
    board(parent, 'Bookcase projecting crown nosing', [width + .023, .031, .045],
      [0, height - .020, .211], m.honeyLight);
  }
  for (let row = 0; row < 3; row++) {
    const y = .12 + row * .502;
    solid(parent, 'Recessed shelf board', [width, .067, depth + .02], [0, y, 0], wood);
    if (detailed) {
      board(parent, 'Separate bookcase shelf nosing', [width - .125, .045, .034],
        [0, y + .004, .187], m.worktop);
      solid(parent, 'Shaded joint below shelf nosing', [width - .125, .012, .018],
        [0, y - .025, .184], m.darkOak);
    }
    for (const side of [-1, 1]) oakPin(parent, [side * (width / 2 - .040), y, .183], 'z', m.darkOak);
    let x = -.463;
    for (let i = 0; i < 10; i++) {
      const n = (row * 31 + i * 17 + variant * 9) % 23;
      const w = .072 + (n % 5) * .010;
      const h = .246 + (n % 7) * .021;
      const volume = group(parent, 'Slightly uneven bound volume', [x + w / 2, y + .039 + h / 2, .066 + (n % 5) * .004]);
      volume.rotation.z = n % 7 === 0 ? .065 : (n % 3 - 1) * .012;
      solid(volume, 'Dyed book spine', [w - .011, h, .154], [0, 0, 0], m.bindings[n % m.bindings.length]);
      solid(volume, 'Uneven exposed pages at the headband', [w - .027, .011, .129],
        [0, h / 2 - .004, -.004], m.paper);
      if (n % 3 === 0) {
        block(volume, 'Stamped spine band', [w - .018, .011, .004], [0, h * .26, .078], m.gilt);
      }
      x += w;
    }
  }
}

export function candelabrum(parent, m) {
  turned(parent, 'Stepped cast-brass pedestal and turned shaft', [
    [.15, 0], [.205, .006], [.225, .025], [.220, .048], [.199, .063], [.174, .071],
    [.151, .102], [.123, .115], [.087, .131], [.065, .158],
    [.056, .204], [.045, .273], [.039, .406], [.044, .477],
    [.057, .501], [.058, .530], [.040, .561], [.035, .624],
    [.033, .891], [.041, .967], [.057, 1.016], [.063, 1.056], [.048, 1.100],
    [.039, 1.188], [.054, 1.269], [.049, 1.395], [.037, 1.436],
  ], m.standBrass, [0, 0, 0]);
  for (const [height, radius] of [[.052, .211], [.145, .078], [.516, .059], [1.050, .063]]) {
    turned(parent, 'Rubbed brass molding ring',
      [[radius - .008, -.009], [radius, -.004], [radius, .005], [radius - .008, .010]],
      m.rimBrass, [0, height, 0]);
  }
  for (const [side, cupHeight, waxHeight] of [[-1, 1.289, .202], [0, 1.45, .171], [1, 1.30, .187]]) {
    const x = side * .278;
    if (side !== 0) {
      stem(parent, 'Swept brass arm with turned-up end', [
        [0, 1.049, 0], [x * .39, 1.063, 0], [x * .76, 1.120, 0],
        [x * .95, 1.189, 0], [x, cupHeight - .027, 0],
      ], .029, m.standBrass);
      stem(parent, 'Small outward scroll beneath candle cup', [
        [x * .66, 1.113, 0], [x * 1.01, 1.157, 0], [x * 1.14, 1.211, 0],
        [x * 1.09, 1.254, 0],
      ], .015, m.rimBrass);
    }
    turned(parent, 'Flared brass candle socket and drip tray', [
      [.023, -.067], [.039, -.051], [.048, -.032], [.074, -.010], [.079, .006],
      [.073, .021], [.053, .027], [.039, .017],
    ], m.standBrass, [x, cupHeight, 0]);
    turned(parent, 'Polished candle cup lip', [[.073, -.007], [.081, 0], [.077, .009]],
      m.rimBrass, [x, cupHeight + .012, 0]);

    const top = cupHeight + waxHeight;
    turned(parent, 'Ivory candle with recessed melted rim', [
      [.033, .016], [.033, .045], [.031, waxHeight - .037], [.036, waxHeight - .016],
      [.032, waxHeight], [.021, waxHeight - .012], [0, waxHeight - .017],
    ], m.candleWax, [x, cupHeight, 0]);
    for (const [dx, z, length] of [[-.026, .019, .041], [.027, .016, .057], [.009, -.028, .032]]) {
      const drip = mesh(parent, 'Melted wax rivulet', lowSphere, m.candleWax,
        [x + dx, top - length * .72, z], [.010, length, .010]);
      drip.rotation.z = side * .13;
    }
    const wick = mesh(parent, 'Charred candle wick', upright, m.ink,
      [x, top + .009, 0], [.007, .032, .007]);
    wick.rotation.z = -.15;
    const flame = mesh(parent, 'Orange teardrop flame with warm core', candleFlame, m.flameGradient,
      [x - .004, top + .012, 0], [1, side === 0 ? 1.03 : .89, .79]);
    flame.rotation.y = side * 1.18;
  }
}

export function desk(parent, m, width, depth, height, wide = false) {
  const alongWidth = width >= depth;
  const span = alongWidth ? depth : width;
  const length = alongWidth ? width : depth;
  const slices = Math.ceil(span / .36);
  const plankWidth = span / slices;
  for (let i = 0; i < slices; i++) {
    const offset = (i + .5) * plankWidth - span / 2;
    const endWear = (wide ? .009 : .004) + (i * 7 % 11) * .0014;
    const joint = wide ? .016 : .004;
    const longEdge = length - endWear;
    const board = wide ? joinedBoard : solid;
    board(parent, 'Lengthwise joined oak worktop', alongWidth
      ? [longEdge, .092, plankWidth - joint] : [plankWidth - joint, .092, longEdge],
      [alongWidth ? endWear * -.25 : offset, height - .045, alongWidth ? offset : endWear * -.25],
      wide ? m.studyOak : i === slices - 1 ? m.honeyLight : m.worktop);
    if (i % 2 === 0) {
      for (const end of [-1, 1]) {
        const distance = end * (length / 2 - .145);
        oakPin(parent, [alongWidth ? distance : offset, height + .001, alongWidth ? offset : distance], 'y', m.darkOak);
      }
    }
  }
  if (wide) {
    solid(parent, 'Dark backing beneath desk plank joints', [width - .068, .042, depth - .055],
      [0, height - .067, 0], m.darkOak);
    for (const end of [-1, 1]) {
      joinedBoard(parent, 'Pegged desk end apron', [.082, .143, depth - .173],
        [end * (width / 2 - .154), height - .162, 0], m.honeyOak);
    }
  }
  for (const side of [-1, 1]) {
    solid(parent, 'Table apron', [width - .16, .13, .075],
      [0, height - .143, side * (depth / 2 - .10)], m.honeyOak);
    if (wide) {
      joinedBoard(parent, 'Desk apron bottom bead', [width - .30, .028, .031],
        [0, height - .205, side * (depth / 2 - .049)], m.studyOak);
    }
    solid(parent, 'Lower longitudinal table stretcher', [width - .22, .067, .061],
      [0, .22, side * (depth / 2 - .123)], m.darkOak);
    for (const end of [-1, 1]) {
      const foot = [end * (width / 2 - .135), 0, side * (depth / 2 - .125)];
      const stake = h => h * (height - .09);
      oakPin(parent, [foot[0], height - .161, side * (depth / 2 - .056)], 'z', m.darkOak);
      if (wide) {
        turned(parent, 'Turned oak leg', [[.037, 0], [.058, .026], [.062, stake(.11)], [.039, stake(.2)],
          [.049, stake(.31)], [.071, stake(.50)], [.052, stake(.66)], [.077, stake(.80)],
          [.084, stake(.85)], [.065, stake(.92)], [.063, stake(1.03)]], m.studyOak, foot);
      } else {
        solid(parent, 'Square oak leg', [.10, height - .07, .10],
          [foot[0], (height - .07) / 2, foot[2]], m.honeyOak);
      }
    }
  }
}

export function shopCounter(parent, m, width, depth, height) {
  const sections = 3;
  const length = depth / sections;
  const plankWidth = width / 2;
  solid(parent, 'Counter joint backing', [width - .07, .07, depth - .08], [0, height - .09, 0], m.darkOak);
  for (let i = 0; i < sections; i++) {
    const z = (i - 1) * length;
    for (const side of [-1, 1]) {
      const x = side * plankWidth / 2;
      joinedBoard(parent, 'Butted counter top plank', [plankWidth - .014, .086, length - .028],
        [x, height - .042, z], (i + (side > 0 ? 1 : 0)) % 3 === 0 ? m.worktop : m.studyOak);
      oakPin(parent, [x, height + .002, z + length / 2 - .12], 'y', m.darkOak);
    }
    joinedBoard(parent, 'Counter side apron with exposed end grain', [width - .068, .12, .054],
      [0, height - .153, z + length / 2 - .096], m.honeyOak);
  }
  for (const side of [-1, 1]) {
    joinedBoard(parent, 'Recessed long counter apron', [.054, .134, depth - .092],
      [side * (width / 2 - .073), height - .145, 0], m.honeyOak);
    for (const fraction of [-.5, -1/6, 1/6, .5]) {
      const z = fraction * (depth - .19);
      const x = side * (width / 2 - .109);
      joinedBoard(parent, 'Square counter support', [.106, height - .09, .109],
        [x, (height - .09) / 2, z], m.honeyOak);
      oakPin(parent, [x + side * .057, height - .148, z], 'x', m.darkOak);
    }
  }
}

export function chair(parent, m, upholstered) {
  const seat = .53;
  solid(parent, 'Chair seat', [.49, .077, .48], [0, seat, 0], m.honeyOak);
  if (upholstered) solid(parent, 'Grey seat pad', [.46, .061, .44], [0, seat + .052, .008], m.seat);
  for (const x of [-1, 1]) {
    solid(parent, 'Front chair leg', [.064, seat + .01, .072], [x * .178, seat / 2, .161], m.honeyOak);
    solid(parent, 'Chair side stretcher', [.045, .046, .365], [x * .175, .20, -.013], m.darkOak);
    const back = solid(parent, 'Tall rear chair stile', [.067, 1.18, .077], [x * .186, .59, -.193], m.honeyOak);
    back.rotation.x = -.04;
  }
  solid(parent, 'Chair front stretcher', [.361, .043, .046], [0, .18, .16], m.darkOak);
  solid(parent, 'Chair crest rail', [.438, .107, .065], [0, 1.13, -.22], m.honeyOak);
  for (const x of [-.102, 0, .102]) {
    solid(parent, 'Chair back slat', [.034, .48, .035], [x, .85, -.21], m.honeyOak);
  }
}

export function drawers(parent, m) {
  solid(parent, 'Drawer cabinet carcass', [.87, 1.48, .49], [0, .756, 0], m.studyOak);
  joinedBoard(parent, 'Drawer cabinet projecting plinth', [.921, .078, .535],
    [0, .059, .006], m.darkOak);
  joinedBoard(parent, 'Golden oak dresser crown', [.93, .078, .56],
    [0, 1.48, .005], m.worktop);
  solid(parent, 'Recessed dark seams behind drawer faces', [.764, 1.247, .020], [0, .743, .248], m.darkOak);
  for (const side of [-1, 1]) {
    joinedBoard(parent, 'Golden dresser face stile', [.052, 1.331, .026], [side * .391, .758, .264], m.honeyLight);
  }
  for (let i = 0; i < 4; i++) {
    const y = .273 + i * .314;
    joinedBoard(parent, 'Beveled inset golden drawer front', [.733, .277, .050],
      [0, y, .272], i % 2 === 0 ? m.worktop : m.studyOak);
    for (const x of [-.068, .068]) {
      mesh(parent, 'Brass fixing for drawer pull', lowSphere, m.brightBrass,
        [x, y + .014, .309], [.015, .018, .017]);
    }
    stem(parent, 'Dark bowed drawer pull with open grip', [
      [-.068, y + .014, .319], [-.038, y - .010, .333], [.038, y - .010, .333], [.068, y + .014, .319],
    ], .010, m.drawerPull);
  }
}

function linenSkirt(parent, m, width, length, y, side) {
  const rows = 72;
  const geo = new THREE.PlaneGeometry(width, .35, rows, 7);
  const pos = geo.getAttribute('position');
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const v = (pos.getY(i) + .175) / .35;
    const phase = x * 33 + Math.sin(x * 11) * .94 + v * .32;
    const pleat = Math.cos(phase) * .69 + Math.cos(phase * 1.92 + .43) * .23;
    const drop = (1 - v) * (1 - v);
    pos.setXYZ(i, x, pos.getY(i) + drop * (pleat * .031 + Math.sin(x * 9) * .018),
      side * (.014 + drop * .037) * pleat);
  }
  geo.computeVertexNormals();
  mesh(parent, 'Gathered ivory bed skirt with irregular pleats', geo, m.bedLinen, [0, y, side * length / 2]);
}

export function fourPosterBed(parent, m) {
  const w = 1.87, d = 2.13;
  solid(parent, 'Recessed bed slat support', [w - .14, .12, d - .14], [0, .551, 0], m.darkOak);
  for (const side of [-1, 1]) {
    joinedBoard(parent, 'Four-poster bed side rail', [.088, .193, d - .078],
      [side * (w / 2 - .051), .536, 0], m.honeyOak);
    joinedBoard(parent, 'Four-poster bed end rail', [w - .074, .207, .093],
      [0, .528, side * (d / 2 - .05)], m.studyOak);
  }
  solid(parent, 'White ticking mattress', [w - .145, .242, d - .155], [0, .736, 0], m.bedLinen);
  solid(parent, 'Recessed carved headboard panel', [w - .14, .40, .077], [0, .955, -d / 2 + .035], m.darkOak);
  const crest = new THREE.Shape();
  crest.moveTo(-.86, 0);
  crest.lineTo(-.86, .115);
  crest.quadraticCurveTo(-.62, .112, -.53, .252);
  crest.quadraticCurveTo(-.32, .402, 0, .444);
  crest.quadraticCurveTo(.32, .402, .53, .252);
  crest.quadraticCurveTo(.62, .112, .86, .115);
  crest.lineTo(.86, 0);
  crest.closePath();
  const crestGeometry = new THREE.ExtrudeGeometry(crest, {
    depth: .08, bevelEnabled: true, bevelSize: .011, bevelThickness: .009, bevelSegments: 2, curveSegments: 8,
  });
  mesh(parent, 'Carved arched bed headboard crest', crestGeometry, m.studyOak, [0, 1.085, -d / 2]);
  joinedBoard(parent, 'Headboard rail with visible joint', [w - .075, .052, .127],
    [0, 1.105, -d / 2 + .041], m.honeyLight);
  for (const x of [-.42, 0, .42]) {
    const carving = solid(parent, 'Oak lozenge on headboard', [.145, .145, .024], [x, .995, -d / 2 + .084], m.honeyLight);
    carving.rotation.z = Math.PI / 4;
  }
  for (const x of [-1, 1]) {
    for (const z of [-1, 1]) {
      const h = z < 0 ? 2.12 : 1.85;
      const px = x * (w / 2 - .030);
      const pz = z * (d / 2 - .031);
      turned(parent, 'Turned bedpost', [[.053, 0], [.076, .038], [.071, .16], [.048, .24],
        [.047, .50], [.061, .58], [.047, .70], [.031, h - .34], [.047, h - .30],
        [.037, h - .25], [.027, h - .17]], m.studyOak, [px, 0, pz]);
      turned(parent, 'Worn pointed bedpost finial', [[.028, 0], [.055, .035], [.043, .086],
        [.023, .130], [.002, .182]], m.honeyLight, [px, h - .176, pz]);
      oakPin(parent, [px + x * .054, .553, pz], 'x', m.darkOak);
    }
    const pillow = mesh(parent, 'Soft lofted linen pillow', pillowForm, m.bedLinen,
      [x * .389, .939, -.746], [.374, .105, .235]);
    pillow.rotation.y = x * .055;
    const side = group(parent, 'Linen on bed side');
    side.rotation.y = Math.PI / 2;
    linenSkirt(side, m, d - .15, w + .04, .667, x);
  }
  linenSkirt(parent, m, w - .04, d + .018, .667, 1);
  const quilt = new THREE.PlaneGeometry(w + .24, 1.79, 42, 38);
  quilt.rotateX(-Math.PI / 2);
  const surface = quilt.attributes.position;
  for (let i = 0; i < surface.count; i++) {
    const x = surface.getX(i), z = surface.getZ(i);
    const sideDrop = THREE.MathUtils.smoothstep(Math.abs(x), w * .483, w * .562);
    const footDrop = THREE.MathUtils.smoothstep(z, .80, .895);
    const drape = 1 - (1 - sideDrop) * (1 - footDrop);
    const ridge = Math.sin(x * 14 + z * 4 + Math.sin(z * 7)) * .016;
    const fold = ridge + Math.sin(z * 12 - x * 5) * .012
      + drape * Math.sin(x * 26 + z * 10) * .013;
    surface.setXYZ(i, x + Math.sign(x) * .024 * sideDrop,
      .946 - drape * .245 + fold, z + footDrop * .047);
  }
  quilt.computeVertexNormals();
  mesh(parent, 'Draped quilt with uneven folded hem', quilt, m.coverlet, [0, 0, .198]);
}

export function chest(parent, m, large) {
  const width = large ? .97 : .59, depth = large ? .56 : .38;
  const base = large ? .32 : .18, radius = width * .27;
  const shell = large ? m.bedChestIron : m.chestBrass;
  solid(parent, 'Strongbox lower case', [width, base, depth], [0, base / 2, 0], shell);
  const shape = new THREE.Shape();
  shape.moveTo(-width / 2, 0);
  shape.absellipse(0, 0, width / 2, radius, Math.PI, Math.PI * 2, true);
  shape.lineTo(width / 2, 0);
  shape.closePath();
  mesh(parent, 'Rounded chest lid', new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: false, curveSegments: 12 }),
    shell, [0, base, -depth / 2]);
  if (large) {
    solid(parent, 'Recessed iron chest lip', [width + .012, .041, depth + .011], [0, base - .012, 0], m.blackIron);
    for (const side of [-1, 1]) {
      solid(parent, 'Gilt chest foot rail', [width + .011, .035, .038],
        [0, .042, side * depth / 2], m.brightBrass);
      solid(parent, 'Gilt chest corner guard', [.039, base - .038, .042],
        [side * (width / 2 - .006), base / 2, depth / 2], m.brightBrass);
      solid(parent, 'Rounded gold lid band terminal', [.078, .047, .042],
        [side * (width / 2 - .009), base + .012, depth / 2], m.brightBrass);
      mesh(parent, 'Round corner pin on black chest', lowSphere, m.brightBrass,
        [side * (width / 2 - .072), .082, depth / 2 + .026], [.017, .017, .012]);
    }
  } else {
    solid(parent, 'Dark seam beneath gold lid', [width + .007, .020, depth + .012], [0, base - .001, 0], m.blackIron);
    solid(parent, 'Pressed rim along gold chest plinth', [width + .017, .027, depth + .013], [0, .024, 0], m.brightBrass);
    for (const x of [-.34, .34]) {
      for (const z of [-1, 1]) {
        solid(parent, 'Folded corner fitting', [.052, .070, .022], [x * width, .046, z * depth / 2], m.brightBrass);
      }
    }
  }
  for (const x of [-.35, .35]) {
    solid(parent, 'Brass chest band', [.039, base, .026], [width * x, base / 2, depth / 2], m.brass);
    for (const fraction of [.20, .75]) {
      mesh(parent, 'Peened chest band rivet', lowSphere, m.blackIron,
        [width * x, base * fraction, depth / 2 + .015], [.012, .012, .009]);
    }
  }
  for (const z of [-1, 1]) {
    const geometry = new THREE.TorusGeometry(1, large ? .076 : .045, large ? 8 : 6, large ? 24 : 20, Math.PI);
    mesh(parent, 'Gilt rim around curved lid', geometry, large ? m.brightBrass : m.brass,
      [0, base, z * (depth / 2 + .001)], [width / 2, radius, .48]);
  }
  solid(parent, 'Chest lockplate', [.094, .094, .037], [0, base * .81, depth / 2 + .013], large ? m.brass : m.brightBrass);
  solid(parent, 'Keyway', [.022, .036, .008], [0, base * .81, depth / 2 + .035], m.blackIron);
  if (!large) {
    solid(parent, 'Hinged hasp crossing lid seam', [.046, .094, .016], [0, base + .011, depth / 2 + .033], m.brightBrass);
    mesh(parent, 'Round hasp pin', lowSphere, m.blackIron, [0, base + .045, depth / 2 + .044], [.011, .011, .007]);
  }
}

export function book(parent, m, opened = false, binding = m.bindings[2], detail = false) {
  solid(parent, 'Book cover', [.31, .035, .24], [0, .025, 0], binding);
  if (opened) {
    solid(parent, 'Dark stitched book gutter', [.030, .034, .220], [0, .045, 0], binding);
    for (const sign of [-1, 1]) {
      const leaf = group(parent, 'Angled parchment signature', [sign * .074, .057, 0]);
      leaf.rotation.z = sign * .17;
      solid(leaf, 'Open book leaf block', [.139, .025, .216], [0, 0, 0], m.paper);
      solid(leaf, 'Inset ivory reading page', [.125, .007, .204], [sign * .002, .016, 0], m.pageIvory);
      for (let line = 0; line < 6; line++) {
        const width = [.076, .083, .071, .085, .077, .052][line];
        block(leaf, 'Dark manuscript line', [width, .003, .005],
          [-.041 + width / 2, .021, -.071 + line * .026], m.ink);
      }
      block(leaf, 'Red illuminated initial', [.017, .003, .020], [-.043, .021, -.072], m.bindings[0]);
    }
  } else {
    solid(parent, 'Page edges', [.279, .044, .212], [0, .052, 0], m.paper);
    solid(parent, 'Closed book upper board', [.309, .025, .239], [0, .081, 0], binding);
    if (detail) {
      solid(parent, 'Raised closed-book leather spine', [.034, .083, .239], [-.139, .052, 0], binding);
      for (const y of [.043, .056, .069]) {
        block(parent, 'Layered fore-edge of book', [.235, .004, .004], [.015, y, .107], m.pageIvory);
      }
      for (const z of [-.081, .082]) {
        block(parent, 'Blind-stamped gilded spine band', [.037, .008, .012], [-.138, .095, z], m.brightBrass);
      }
      block(parent, 'Small brass book clasp', [.054, .012, .021], [.134, .093, -.009], m.brightBrass);
    }
  }
}

export function wand(parent, m, color, length = .63, head = 'diamond') {
  const tip = -length * .48;
  const shaft = mesh(parent, 'Tapered blue steel wand shaft', taper, m.wandSteel,
    [length * .045, .027, 0], [.028, length * .92, .028]);
  shaft.rotation.z = Math.PI / 2;
  for (const x of [tip + .083, length * .43]) {
    const fitting = mesh(parent, 'Turned brass wand ferrule', upright, m.brightBrass,
      [x, .029, 0], [.034, .041, .034]);
    fitting.rotation.z = Math.PI / 2;
  }
  mesh(parent, 'Rounded silver wand pommel', lowSphere, m.wandSteel,
    [length * .51, .029, 0], [.035, .024, .025]);
  if (head === 'ring') {
    const ring = mesh(parent, 'Open brass wand loop', new THREE.TorusGeometry(.071, .018, 9, 20),
      m.brightBrass, [tip, .044, 0]);
    ring.rotation.x = Math.PI / 2;
  } else if (head === 'cross') {
    for (const size of [[.171, .035, .052], [.057, .035, .165]]) {
      solid(parent, 'Crossed gilt wand mount', size, [tip, .037, 0], m.brightBrass);
    }
  } else {
    const mount = solid(parent, 'Diamond brass wand bezel', [.143, .040, .143], [tip, .038, 0], m.brightBrass);
    mount.rotation.y = Math.PI / 4;
  }
  if (head !== 'ring') {
    mesh(parent, 'Faceted crystal inset', jewel, color, [tip, .065, 0], [.049, .029, .049]);
  }
}

export function globe(parent, m, pale = false) {
  turned(parent, 'Tiered crystal ball pedestal', [[.127, 0], [.127, .031], [.104, .047], [.087, .078],
    [.116, .099], [.119, .124], [.103, .135]], m.brightBrass, [0, 0, 0]);
  for (const angle of [0, Math.PI * 2 / 3, Math.PI * 4 / 3]) {
    const x = Math.cos(angle), z = Math.sin(angle);
    stem(parent, 'Brass crystal seat claw', [[x * .075, .09, z * .075], [x * .123, .133, z * .123],
      [x * .119, .186, z * .119]], .014, m.brightBrass);
  }
  mesh(parent, 'Polished crystal sphere', polishedBall, pale ? m.paleOrb : m.studyOrb,
    [0, .252, 0], [.151, .151, .151]);
}

const leafBlade = new THREE.PlaneGeometry(1, 1, 8, 2);
const leafVertices = leafBlade.attributes.position;
for (let i = 0; i < leafVertices.count; i++) {
  const t = leafVertices.getX(i) + .5;
  const across = leafVertices.getY(i);
  const breadth = .025 + Math.sin(Math.PI * t) ** .86;
  leafVertices.setXYZ(i, t, Math.sin(Math.PI * t) * (.17 - Math.abs(across) * .19) - t * t * .13,
    -across * breadth);
}
leafBlade.computeVertexNormals();

export function pot(parent, m, size = 1, blossoms = false) {
  turned(parent, 'Rounded amber clay flower pot', [
    [.10, .006], [.126, .012], [.16, .056], [.192, .112], [.212, .192],
    [.219, .255], [.203, .292], [.182, .298], [.174, .265], [.141, .083],
  ], m.potClay, [0, 0, 0]);
  turned(parent, 'Rolled ochre rim of flower pot',
    [[.188, .263], [.217, .268], [.222, .284], [.215, .303], [.184, .303], [.18, .289]],
    m.potRim, [0, 0, 0]);
  mesh(parent, 'Potting soil', upright, m.soil, [0, .262, 0], [.173, .017, .173]);
  for (let i = 0; i < 28; i++) {
    const az = i * 2.399963;
    const radial = .10 + (i % 7) * .034;
    const y = .29 + (i * 13 % 17) * (.019 + (blossoms ? .005 : 0));
    const x = Math.cos(az) * radial;
    const z = Math.sin(az) * radial;
    stem(parent, 'Branching stem below pointed leaf', [[x * .18, .258, z * .18],
      [x * .48, (y + .26) * .5, z * .48], [x, y, z]], .005, m.stem);
    const blade = mesh(parent, 'Pointed leaf with raised folded midrib', leafBlade, m.leaves[i % 3],
      [x, y, z], [.113 + (i % 4) * .026, .155, .055 + (i % 5) * .010]);
    blade.rotation.y = -az;
    blade.rotation.z = .29 - (i % 6) * .115;
  }
  if (blossoms) {
    for (const [x, z, height] of [[-.16, .04, .81], [.045, -.125, .93], [.15, .113, .75], [-.039, .193, .70]]) {
      stem(parent, 'Slender upright purple flowering spike',
        [[x * .21, .265, z * .21], [x * .68, .57, z * .77], [x, height, z]], .007, m.stem);
      for (let i = 0; i < 6; i++) {
        const y = height - i * .032;
        const az = i * 2.399963;
        mesh(parent, 'Small lilac flower on spike', lowSphere, i % 3 ? m.blossom : m.blossomTip,
          [x * (.89 + .11 * (1 - i / 6)) + Math.cos(az) * .022, y, z + Math.sin(az) * .019],
          [.018 + i * .0018, .018, .017 + i * .0018]);
      }
    }
  }
  parent.scale.setScalar(size);
}

export function displayCrystal(parent, m) {
  solid(parent, 'Square charcoal pedestal foot', [.57, .105, .57], [0, .065, 0], m.blackIron);
  solid(parent, 'Square beveled gilt pedestal edge', [.54, .044, .54], [0, .130, 0], m.brightBrass);
  solid(parent, 'Recessed octagonal green step', [.444, .050, .444], [0, .177, 0], m.greenStand);
  turned(parent, 'Tall painted green display column', [
    [.20, .184], [.198, .229], [.139, .266], [.103, .332], [.083, .871],
    [.113, .993], [.153, 1.029], [.177, 1.078],
  ], m.greenStand, [0, 0, 0]);
  for (let i = 0; i < 4; ++i) {
    const a = i * Math.PI / 2;
    const x = Math.cos(a);
    const z = Math.sin(a);
    stem(parent, 'Gilt rib on green display pedestal', [
      [x * .20, .20, z * .20], [x * .177, .32, z * .177],
      [x * .122, .65, z * .122], [x * .176, .98, z * .176],
    ], .020, m.brightBrass);
  }
  solid(parent, 'Dark square crystal tray', [.492, .062, .492], [0, 1.087, 0], m.greenStand);
  solid(parent, 'Fine gilt tray lip', [.498, .033, .498], [0, 1.133, 0], m.brightBrass);
  solid(parent, 'Raised crimson cushion inside bell', [.425, .071, .425], [0, 1.178, 0], m.displayCrimson);
  turned(parent, 'Gold socket for crystal blade',
    [[.071, 0], [.077, .031], [.051, .063], [.048, .107]], m.brightBrass, [0, 1.211, 0]);

  const blade = new THREE.CylinderGeometry(.038, .056, .407, 5);
  mesh(parent, 'Tall luminous cyan crystal facets', blade, m.displayCrystal,
    [.004, 1.476, 0]).rotation.y = .36;
  mesh(parent, 'Bright blue crystal point', jewel, m.displayCrystal,
    [.004, 1.695, 0], [.039, .086, .039]);
  mesh(parent, 'Smaller golden crystal at the blade foot', jewel, m.displayGold,
    [-.024, 1.298, .047], [.028, .116, .027]);

  const profile = [[.253, 0], [.260, .021], [.253, .132], [.237, .272], [.219, .424],
    [.198, .525], [.168, .610], [.124, .668], [.077, .706], [.037, .719], [0, .72]];
  const y0 = 1.199;
  turned(parent, 'Tall transparent bell jar with rolled glass foot', profile, m.displayGlass, [0, y0, 0]);
  turned(parent, 'Raised pale glass foot ring',
    [[.249, 0], [.263, .009], [.259, .025], [.249, .031]], m.glassRim, [0, y0, 0]);

  for (const [angle, width] of [[-.54, .18], [2.09, .125]]) {
    const vertices = [];
    const uvs = [];
    for (let i = 1; i < profile.length; i++) {
      for (const [row, sign] of [[i - 1, -1], [i - 1, 1], [i, 1], [i - 1, -1], [i, 1], [i, -1]]) {
        const [radius, y] = profile[row];
        const taper = Math.sin(Math.PI * y / .72);
        const a = angle + sign * width * taper;
        vertices.push((radius + .001) * Math.sin(a), y, (radius + .001) * Math.cos(a));
        uvs.push(sign > 0 ? 1 : 0, y / .72);
      }
    }
    const reflection = new THREE.BufferGeometry();
    reflection.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
    reflection.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    reflection.computeVertexNormals();
    mesh(parent, 'Slim silver reflection running over the bell', reflection, m.glassRim, [0, y0, 0]);
  }
}

export function shopSign(parent, m) {
  solid(parent, 'Vertical iron wall plate', [.042, .44, .119], [.021, -.120, 0], m.signIron);
  for (const y of [-.288, .036]) {
    mesh(parent, 'Visible iron bracket rivet', lowSphere, m.blackIron, [.051, y, 0], [.018, .027, .027]);
  }
  stem(parent, 'Outward forged hanger arm', [[.025, 0, 0], [.34, .019, 0],
    [.695, .005, 0], [.965, -.013, 0]], .032, m.signIron);
  stem(parent, 'Sweeping diagonal iron bracket support',
    [[.036, -.288, 0], [.172, -.193, 0], [.325, -.078, 0], [.59, .007, 0]], .032, m.signIron);
  for (const [cx, diameter] of [[.302, .171], [.638, .126]]) {
    const points = Array.from({length: 15}, (_, i) => {
      const t = i / 14;
      const a = -.63 + Math.PI * 1.77 * t;
      const r = diameter * (1 - .75 * t);
      return [cx + Math.cos(a) * r, .127 + Math.sin(a) * r, 0];
    });
    stem(parent, 'Forged scroll atop shop bracket', points, .029, m.signIron);
  }
  mesh(parent, 'Forged terminal of sign bracket', lowSphere, m.signIron, [.976, -.014, 0], [.042, .035, .039]);
  for (const x of [.39, .869]) {
    mesh(parent, 'Iron ring for hanging the sign', new THREE.TorusGeometry(.040, .012, 7, 14),
      m.signIron, [x, -.064, 0]);
  }

  const board = new THREE.Shape();
  board.moveTo(-.30, .189);
  board.lineTo(.30, .189); board.lineTo(.30, -.186);
  board.quadraticCurveTo(.18, -.236, 0, -.262);
  board.quadraticCurveTo(-.18, -.236, -.30, -.186); board.closePath();
  mesh(parent, 'Hanging navy oak shop sign',
    new THREE.ExtrudeGeometry(board, { depth: .047, bevelEnabled: true, bevelSegments: 1,
      bevelSize: .009, bevelThickness: .008 }), m.bluePaint, [.63, -.302, -.023]);
  for (const z of [-.027, .027]) {
    stem(parent, 'Thin antique gold border of navy sign', [
      [.347, -.124, z], [.346, -.475, z], [.63, -.549, z], [.914, -.475, z], [.913, -.124, z],
    ], .013, m.goldPaint);
    const crest = solid(parent, 'Pale four-point guild emblem', [.137, .137, .013],
      [.626, -.325, z], m.signIvory);
    crest.rotation.z = Math.PI / 4;
    block(parent, 'Short gold guild emblem accent', [.102, .024, .014], [.626, -.437, z], m.goldPaint);
  }
}

export function outdoorBrazier(parent, m) {
  turned(parent, 'Wide lipped forged brazier bowl', [
    [.052, .628], [.132, .639], [.212, .670], [.270, .721], [.285, .751], [.283, .773],
    [.260, .783], [.246, .768], [.240, .728], [.198, .690],
  ], m.signIron, [0, 0, 0]);
  turned(parent, 'Warm metallic outer brazier rim',
    [[.272, .749], [.287, .757], [.289, .774], [.273, .783]], m.brazierRim, [0, 0, 0]);
  for (let i = 0; i < 3; ++i) {
    const angle = i * Math.PI * 2 / 3;
    const x = Math.cos(angle);
    const z = Math.sin(angle);
    stem(parent, 'Curved tripod iron leg of brazier',
      [[x * .243, .012, z * .243], [x * .205, .232, z * .205], [x * .145, .449, z * .145],
        [x * .172, .619, z * .172], [x * .230, .708, z * .230]], .024, m.signIron);
  }
  turned(parent, 'Charcoal bed below glowing coals',
    [[0, .696], [.202, .697], [.242, .727], [.240, .746], [.205, .758], [0, .758]], m.blackIron, [0, 0, 0]);
  const coal = new THREE.IcosahedronGeometry(1, 0);
  for (let i = 0; i < 34; i++) {
    const theta = i * 2.399963;
    const r = .217 * Math.sqrt((i + .5) / 34);
    const x = Math.cos(theta) * r;
    const z = Math.sin(theta) * r;
    const base = .752 + .013 * Math.cos(i * 6.2);
    const char = mesh(parent, 'Irregular charred lump below ember face', coal, m.blackIron,
      [x, base, z], [.039 + (i % 3) * .007, .019, .035]);
    char.rotation.set(i * .19, theta, i * .14);
    if (i % 6 !== 0) {
      const glow = mesh(parent, 'Hot coal face in orange or golden yellow', coal,
        i % 5 < 2 ? m.emberGold : m.emberOrange, [x * .981, base + .013, z * .981],
        [.047 + (i % 3) * .004, .016, .038]);
      glow.rotation.y = theta;
    }
  }
}
