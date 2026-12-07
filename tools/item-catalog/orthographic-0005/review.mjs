import * as THREE from 'three';
import { buildModel, output, spec } from './model.mjs';

function assert(ok, message) {
  if (!ok) throw new Error(message);
}

export async function inspect(lod) {
  const model = await buildModel(lod, 'new', '', true);
  const mesh = model.children[0];
  mesh.updateMatrixWorld();
  const { position, normal } = mesh.geometry.attributes;
  const low = mesh.geometry.boundingBox.min.toArray(), high = mesh.geometry.boundingBox.max.toArray();
  const faces = new Map();
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const ab = new THREE.Vector3(), ac = new THREE.Vector3(), n = new THREE.Vector3();
  const key = p => p.toArray().map(v => Math.round(v * 1e6)).join(',');
  for (let i = 0; i < position.count; i += 3) {
    a.fromBufferAttribute(position, i);
    b.fromBufferAttribute(position, i + 1);
    c.fromBufferAttribute(position, i + 2);
    const outward = ab.subVectors(b, a).cross(ac.subVectors(c, a));
    assert(outward.lengthSq() > 1e-15, `退化面 ${i / 3}`);
    assert(outward.normalize().dot(n.fromBufferAttribute(normal, i)) > -.01, `法线反向 ${i / 3}`);
    const vertices = [key(a), key(b), key(c), key(a)];
    for (let j = 0; j < 3; j++) {
      const p = vertices[j], q = vertices[j + 1];
      const edge = p < q ? `${p}|${q}` : `${q}|${p}`;
      const uses = faces.get(edge) ?? { count: 0, winding: 0 };
      uses.count++;
      uses.winding += p < q ? 1 : -1;
      faces.set(edge, uses);
    }
  }
  const badEdges = [...faces].filter(([, { count, winding }]) => count !== 2 || winding !== 0);
  assert(!badEdges.length, `网格有 ${badEdges.length} 条开放或不一致的边 ${JSON.stringify(badEdges.slice(0, 6))}`);
  assert(low.every((x, i) => Math.abs(x - [0, 0, -.1095][i]) <= .0001) &&
    high.every((x, i) => Math.abs(x - [.52, 1.512, .1095][i]) <= .0001), '实体尺寸错误');
  const hit = (x, y) => [-1, 1].map(side => new THREE.Raycaster(
    new THREE.Vector3(x, y, side), new THREE.Vector3(0, 0, -side)
  ).intersectObject(mesh).length > 0);
  assert(hit(.065, 1.19).every(value => !value), '椭圆孔被挡住');
  assert(hit(.22, 1.19).every(Boolean), '环壁未闭合');
  assert(hit(.49, .887).every(Boolean) && hit(.49, .716).every(Boolean), '横梁端部缺少上下扩张');
  assert(hit(.119, .055).every(Boolean) && hit(.08, .45).every(Boolean), '竖梁或加宽底脚缺失');
  const seam = new THREE.Raycaster(new THREE.Vector3(-.1, .4, 0), new THREE.Vector3(1, 0, 0))
    .intersectObject(mesh)[0];
  assert(seam && Math.abs(seam.point.x) < 1e-7, '接合面未落在 X=0');
  const support = new THREE.Raycaster(new THREE.Vector3(.05, -.1, 0), new THREE.Vector3(0, 1, 0))
    .intersectObject(mesh)[0];
  assert(support && Math.abs(support.point.y) < 1e-7, '底脚接触未落在 Y=0');
  mesh.geometry.dispose();
  mesh.material.dispose();
  return { lod, triangleCount: position.count / 3, localBoundsM: [low, high],
    manifold: true, openingThroughZ: true, flare: true, supportY: 0, seamX: 0 };
}

function projection(renderer, scene, size, anchor, axes) {
  const [width, height] = size;
  const sx = 2 / width, sy = -2 / height;
  const [x, y, z] = axes;
  const camera = new THREE.Camera();
  camera.projectionMatrix.set(
    sx * x[0], sx * y[0], sx * z[0], anchor[0] * sx - 1,
    sy * x[1], sy * y[1], sy * z[1], anchor[1] * sy + 1,
    -.17, -.13, -.19, 0,
    0, 0, 0, 1
  );
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  scene.traverse(node => { node.frustumCulled = false; });
  renderer.render(scene, camera);
}

function image(url) {
  return new Promise((resolve, reject) => {
    const source = new Image();
    source.onload = () => resolve(source);
    source.onerror = reject;
    source.src = url.href;
  });
}

export async function reproject() {
  const meta = await spec;
  const { sprite, fittedProjectionPerM, fittedMatingFootPx } = meta.reference;
  const { span, height, depth } = fittedProjectionPerM;
  const src = await image(new URL(sprite, output));
  const model = await buildModel('high', 'new', '', true);
  model.rotation.y = 0;
  const scene = new THREE.Scene();
  scene.add(model, new THREE.HemisphereLight(0xfffaf0, 0x505454, 2.4));
  const light = new THREE.DirectionalLight(0xffefd8, 2.1);
  light.position.set(-1, 3, 2);
  scene.add(light);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  const size = [60, 89];
  const magnification = 6;
  renderer.setSize(size[0] * magnification, size[1] * magnification);
  const assembly = model.children[0].clone();
  assembly.scale.x = -1;
  const canvas = document.createElement('canvas');
  canvas.width = 1224;
  canvas.height = 640;
  const context = canvas.getContext('2d');
  context.fillStyle = '#222c29';
  context.fillRect(0, 0, canvas.width, canvas.height);
  const captions = ['原图 · 0x0005', '素模 · 拟合斜视', '素模 · 镜像试拼'];
  const note = ['44×89 px，保留完整透明裁框', '以原图可见落脚处定位', '由 X=0 镜像合拢，环孔仍贯通'];
  for (const [index, caption] of captions.entries()) {
    const left = 18 + index * 402;
    context.fillStyle = '#192321';
    context.fillRect(left, 18, 385, 604);
    context.textAlign = 'center';
    context.fillStyle = '#eee9da';
    context.font = '24px system-ui, sans-serif';
    context.fillText(caption, left + 192, 57);
    context.font = '15px system-ui, sans-serif';
    context.fillStyle = '#bfcac3';
    context.fillText(note[index], left + 192, 600);
    if (index === 0) {
      context.imageSmoothingEnabled = false;
      context.drawImage(src, left + 90, 74, 44 * magnification, 89 * magnification);
    } else {
      if (index === 2) model.add(assembly);
      const anchor = [fittedMatingFootPx[0] + (index === 1 ? 12 : 23), fittedMatingFootPx[1]];
      projection(renderer, scene, size, anchor, [span, height, depth]);
      context.imageSmoothingEnabled = true;
      context.drawImage(renderer.domElement, left + 12, 74);
    }
  }
  model.children[0].geometry.dispose();
  model.children[0].material.dispose();
  renderer.dispose();
  return canvas.toDataURL('image/png').split(',')[1];
}

export async function drawing() {
  const meta = await spec;
  const model = await buildModel('high', 'new', '', true);
  const { position } = model.children[0].geometry.attributes;
  const projectors = [([x, y]) => [x, -y], ([, y, z]) => [z, -y],
    ([x, , z]) => [x, z], ([x, , z]) => [x, -z]];
  function silhouette(project, mirror) {
    const parts = [];
    for (let i = 0; i < position.count; i += 3) {
      const vertices = [i, i + 1, i + 2].map(v =>
        project([(mirror ? -1 : 1) * position.getX(v), position.getY(v), position.getZ(v)])
          .map(n => Math.round(n * 100000) / 100));
      const [a, b, c] = vertices;
      const area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
      if (area <= .001) continue;
      parts.push(`M${a.join(',')}L${b.join(',')}L${c.join(',')}Z`);
    }
    return parts.join('');
  }
  const [front, side, top, bottom] = projectors.map(project => silhouette(project, false));
  const mirror = silhouette(projectors[0], true);
  model.children[0].geometry.dispose();
  model.children[0].material.dispose();
  const foot = meta.sideAndPlan.soleSpanM * 1000;
  const rad = meta.sideAndPlan.soleDepthM * 500;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 750" role="img">
    <title>0x0005 共同基准四视图</title>
    <rect width="1200" height="750" fill="#202a27"/>
    <g font-family="system-ui, sans-serif" fill="#efe7d5">
      <text x="36" y="52" font-size="30">0x0005 · 石雕 Ankh 四视图</text>
      <text x="36" y="83" font-size="17">同一比例尺 · 毫米 · 底面 Y=0 · 接合面 X=0</text>
      <text x="36" y="136" font-size="22">正视 · 整件与右半</text>
      <text x="400" y="136" font-size="22">侧视 · 石体厚度</text>
      <text x="699" y="136" font-size="22">顶视 · 整体投影</text>
      <text x="699" y="342" font-size="22">底视 · 底脚接触区</text>
      <g font-size="16" fill="#d1cab7">
        <text x="36" y="698">宽 1040 / 半跨 520 · 高 1512</text>
        <text x="400" y="698">深 219（推定）</text>
        <text x="699" y="253">冠顶位于接合线，+Z 为正面</text>
        <text x="699" y="460">橙色为平底接触区，+Z 在上</text>
        <text x="699" y="662">比例尺 250 mm</text>
      </g>
    </g>
    <g fill="#c0ae85" transform="translate(209 648) scale(.31)"><path d="${front}"/><path fill="#736f5e" d="${mirror}"/><path d="M0 40v-1592" stroke="#88beb5" stroke-width="4" stroke-dasharray="13 9"/></g>
    <path fill="#c0ae85" transform="translate(501 648) scale(.31)" d="${side}"/>
    <g transform="translate(705 200) scale(.31)"><path fill="#c0ae85" d="${top}"/><path fill="none" stroke="#88beb5" stroke-width="4" d="M0 -135v270"/><circle cx="0" cy="0" r="10" fill="#f1bb78"/></g>
    <g transform="translate(705 405) scale(.31)"><path fill="#c0ae85" d="${bottom}"/><path d="M0 ${-rad}H${foot}V${rad}H0Z" fill="#e3a361" opacity=".8"/><path fill="none" stroke="#88beb5" stroke-width="4" d="M0 -135v270"/></g>
    <path d="M700 632h77.5m-77.5-4v8m77.5-8v8" stroke="#eee6d0" stroke-width="2"/>
  </svg>`;
}
