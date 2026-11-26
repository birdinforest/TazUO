import * as THREE from 'three';
import {
  bayWidth, block, floorBay, foundationBay, gable, group, ridge, roofSlope, steps, wallBay, wallHeight,
} from './components.mjs';

const columns = 5;
const rows = 4;
const width = bayWidth * columns;
const depth = bayWidth * rows;
const floorY = .374;
const roofDepth = depth / 2 + .29;
const roofWidth = width + .61;
const eaveY = floorY + wallHeight + .024;
const slope = .479 / .878;
const rise = roofDepth * slope;

const elevations = [
  { name: 'South elevation', position: [0, floorY, depth / 2], angle: 0,
    bays: ['brace-left', 'window-wall', 'door-wall', 'window-wall', 'brace-right'] },
  { name: 'East elevation', position: [width / 2, floorY, 0], angle: Math.PI / 2,
    bays: ['post', 'window-wall', 'post', 'brace-right'], gable: true },
  { name: 'North elevation', position: [0, floorY, -depth / 2], angle: Math.PI,
    bays: ['brace-left', 'post', 'window-wall', 'post', 'brace-right'] },
  { name: 'West elevation', position: [-width / 2, floorY, 0], angle: -Math.PI / 2,
    bays: ['brace-left', 'window-wall', 'post', 'post'], gable: true },
];

export function buildHouse(materials) {
  const house = group(null, 'Skara Timber House · component build');
  const base = group(house, 'Stone foundation');
  const decking = group(house, 'Floor system', [0, floorY - .075, 0]);
  for (let column = 0; column < columns; column++) {
    for (let row = 0; row < rows; row++) {
      const x = (column - (columns - 1) / 2) * bayWidth;
      const z = (row - (rows - 1) / 2) * bayWidth;
      floorBay(decking, materials).position.set(x, 0, z);
    }
  }
  const entrance = steps(base, materials);
  entrance.position.z = depth / 2 + .37;
  const walls = elevations.map(({ name, position, angle, bays, gable: endWall }) => {
    const footing = group(base, `${name} footing`, [position[0], 0, position[2]]);
    footing.rotation.y = angle;
    const wall = group(house, name, position);
    wall.rotation.y = angle;
    for (let i = 0; i < bays.length; i++) {
      const x = (i - (bays.length - 1) / 2) * bayWidth;
      const edge = i === 0 ? -1 : i === bays.length - 1 ? 1 : 0;
      const trim = endWall ? -.25 : .29;
      foundationBay(footing, materials, bayWidth + Math.abs(edge) * trim).position.x = x + edge * trim / 2;
      wallBay(wall, bays[i], materials, x);
    }
    block(wall, 'Continuous sill beam', [bays.length * bayWidth, .10, .252], [0, -.022, 0], materials.oak, true);
    if (endWall) {
      gable(wall, materials, depth, depth / 2 * slope).position.y = wallHeight + .046;
      for (const side of [-1, 1]) {
        block(wall, 'Structural corner post', [.145, wallHeight + .055, .24],
          [side * depth / 2, (wallHeight - .035) / 2, 0], materials.oak, true);
      }
    }
    return wall;
  });

  const roof = group(house, 'Roof system');
  for (const side of [1, -1]) {
    const pitch = roofSlope(roof, materials, side === 1 ? 'south' : 'north', roofWidth, Math.hypot(roofDepth, rise));
    pitch.position.set(0, eaveY + rise / 2, side * roofDepth / 2);
    pitch.rotation.order = 'YXZ';
    pitch.rotation.set(-Math.PI / 2 + Math.atan(slope), side === 1 ? 0 : Math.PI, 0, 'YXZ');
  }
  ridge(roof, materials, roofWidth + .06).position.y = eaveY + rise + .11;

  const hinge = house.getObjectByName('Door leaf hinge');
  const movable = [
    [decking, new THREE.Vector3(0, .19, 0)],
    [roof, new THREE.Vector3(0, 1.65, 0)],
    ...walls.map(wall => [wall, new THREE.Vector3(wall.position.x, 0, wall.position.z).normalize().multiplyScalar(.72)]),
  ].map(([node, offset]) => ({ node, offset, home: node.position.clone() }));
  return {
    house,
    setView(view) {
      for (const { node, offset, home } of movable) {
        node.position.copy(home);
        if (view === 'exploded') node.position.add(offset);
      }
      roof.visible = view !== 'interior';
      hinge.rotation.y = view === 'interior' ? .92 : 0;
    },
  };
}
