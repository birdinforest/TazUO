import * as THREE from '../../house-3d/node_modules/three/build/three.module.js';

function profile(parent, name, points, side, depth, quality, material, height = 0) {
  const shape = new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x * side, y + height)));
  const geometry = new THREE.ExtrudeGeometry(shape, {
    depth, bevelEnabled: true, bevelSize: quality.bevelM, bevelThickness: quality.bevelM,
    bevelSegments: quality.bevelSegments, curveSegments: 1,
  });
  geometry.translate(0, 0, -depth / 2);
  const positions = geometry.getAttribute('position');
  for (let i = 0; i < positions.count; i++) {
    positions.setX(i, side * Math.max(0, side * positions.getX(i)));
    positions.setY(i, Math.max(0, positions.getY(i)));
  }
  geometry.computeVertexNormals();
  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = name;
  parent.add(mesh);
  return mesh;
}

function ring(ankh, segments) {
  const contour = (width, rise, reverse) => Array.from({ length: segments + 1 }, (_, i) => {
    const t = Math.PI * (reverse ? segments - i : i) / segments;
    return [width * Math.sin(t) ** .82, ankh.centerY + rise * Math.cos(t) - .030 * Math.sin(t) ** 2];
  });
  return [...contour(ankh.outerWidth, ankh.outerRise, false), ...contour(ankh.innerWidth, ankh.innerRise, true)];
}

export function buildAnkhGeometry(root, item, quality, design, { stone, bronze }, high) {
  const side = item.side;
  profile(root, 'Chiseled half loop', ring(design, quality.ringSegments), side, design.stoneDepth, quality, stone);
  profile(root, 'Tapered upright', [[0, .003], [.118, .012], [.153, .80], [.113, 1.054], [0, 1.058]],
    side, design.stoneDepth, quality, stone);
  profile(root, 'Raised cross arm', [[0, .727], [.382, .738], [.493, .797], [design.armReach, .902],
    [.455, .943], [.308, .852], [0, .841]], side, design.stoneDepth * .94, quality, stone);
  profile(root, 'Bronze collar', [[0, .693], [.157, .693], [.164, .746], [0, .752]],
    side, design.stoneDepth + .040, quality, bronze);
  if (high) {
    for (const face of [-1, 1]) for (const [x, y] of [[.081, .72], [.340, .811], [.421, .85]]) {
      const mesh = new THREE.Mesh(new THREE.IcosahedronGeometry(.021, 1), bronze);
      mesh.name = 'Inset gilt boss';
      mesh.position.set(x * side, y, face * .110);
      mesh.scale.z = .54;
      root.add(mesh);
    }
  }
  root.rotation.y = THREE.MathUtils.degToRad(item.yawDegrees);
  return root;
}
