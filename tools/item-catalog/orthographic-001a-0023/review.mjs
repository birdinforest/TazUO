import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { modelCamera } from '../../house-3d/map-building.mjs';
import { build, output, release, spec } from './model.mjs';

export const comparison = {
  framePx: [54, 114], anchorPx: [27, 87], magnification: 5,
  directional: { color: '#fff3df', intensity: 1.9, position: [-3, 5, 5] },
  hemisphere: { sky: '#eeeade', ground: '#705745', intensity: 1.65 },
  toneMapping: 'NoToneMapping',
};

export function previousURL(graphic, lod, condition) {
  return new URL(`../models/item/${graphic}/${graphic}-next-100-v1-threejs-${lod}-${condition}.glb`, output);
}
export function disposeGLB(root) {
  root.traverse(node => {
    if (!node.isMesh) return;
    node.geometry.dispose();
    const mat = node.material;
    for (const tex of new Set([mat.map, mat.normalMap, mat.aoMap, mat.roughnessMap, mat.metalnessMap])) tex?.dispose();
    mat.dispose();
  });
}

function renderKit() {
  const { directional, hemisphere } = comparison;
  const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true });
  const scene = new THREE.Scene();
  const light = new THREE.DirectionalLight(directional.color, directional.intensity);
  light.position.fromArray(directional.position);
  scene.add(light, new THREE.HemisphereLight(hemisphere.sky, hemisphere.ground, hemisphere.intensity));
  return { renderer, scene };
}

function canvas(width, height, title, subtitle) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#222e2a';
  ctx.fillRect(0, 0, width, height);
  ctx.fillStyle = '#f3ead5';
  ctx.font = '26px system-ui';
  ctx.fillText(title, 23, 40);
  ctx.font = '15px system-ui';
  ctx.fillText(subtitle, 23, 64);
  return {canvas, ctx};
}

function card(ctx, x, y, w, h, title) {
  ctx.fillStyle = '#192420';
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = '#f3ead5';
  ctx.font = '18px system-ui';
  ctx.fillText(title, x + 13, y + 25);
}

const png = canvas => canvas.toDataURL('image/png').split(',')[1];

export async function checkGeometry() {
  const design = await spec;
  const report = {};
  for (const [graphic, item] of Object.entries(design.items)) {
    report[graphic] = {};
    for (const lod of ['high', 'low']) {
      const root = await build(graphic, lod, 'new', { bare: true });
      root.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(root);
      const bounds = [box.min, box.max].map(point => point.toArray().map(num => Number(num.toFixed(6))));
      if (bounds[0][1] !== 0 || bounds[1][1] !== design.heightM) throw new Error(`0x${graphic} · 支承或可见高度不符 ${JSON.stringify(bounds)}`);
      let triangles = 0;
      const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
      for (const mesh of root.children) {
        const { position, uv, normal } = mesh.geometry.attributes;
        if (uv.count !== position.count || normal.count !== position.count) throw new Error('顶点属性无效。');
        for (let i = 0; i < position.count; i += 3) {
          a.fromBufferAttribute(position, i);
          b.fromBufferAttribute(position, i + 1);
          c.fromBufferAttribute(position, i + 2);
          if (b.sub(a).cross(c.sub(a)).lengthSq() <= 1e-15) throw new Error(`0x${graphic} · 退化面`);
        }
        triangles += position.count / 3;
      }
      if (item.axes.length) {
        for (const axis of item.axes) {
          for (const span of [-.578, .578]) {
            const origin = axis === 'x' ? [span, design.heightM * .5, 1.6] : [1.6, design.heightM * .5, span];
            const direction = axis === 'x' ? [0, 0, -1] : [-1, 0, 0];
            const ray = new THREE.Raycaster(new THREE.Vector3(...origin), new THREE.Vector3(...direction));
            if (!ray.intersectObject(root, true).length) throw new Error(`0x${graphic} · 格端存在可见空隙`);
          }
        }
      }
      if (item.corner || item.pier) {
        const floor = new THREE.Raycaster(new THREE.Vector3(.58, -.30, .58), new THREE.Vector3(0, 1, 0))
          .intersectObject(root, true)[0];
        if (!floor || floor.point.y > 1e-6) throw new Error(`0x${graphic} · 木柱未落地`);
      }
      if (item.window) {
        const axis = item.axes[0];
        for (const sign of [-1, 1]) {
          for (const horizontal of [-.175, 0, .175]) for (const vertical of [1.08, 1.36, 1.72]) {
            const origin = axis === 'x' ? [horizontal, vertical, .58+sign] : [.58+sign, vertical, horizontal];
            const direction = axis === 'x' ? [0, 0, -sign] : [-sign, 0, 0];
            const ray = new THREE.Raycaster(new THREE.Vector3(...origin), new THREE.Vector3(...direction));
            if (ray.intersectObject(root,true).length) throw new Error(`0x${graphic} · 窗洞被阻挡`);
          }
        }
      }
      if (item.corner) {
        const course = design.courseHeightsM;
        const stone = root.getObjectByName('stone');
        let base = 0;
        // At each course, a ray near the inside of the elbow confirms the long leg flips.
        for (const [r,h] of course.entries()) {
          const y = base + .49*h;
          for (const axis of ['x','z']) {
            const ray = axis === 'x' ?
              new THREE.Raycaster(new THREE.Vector3(.40,y,.60),new THREE.Vector3(1,0,0),0,.15) :
              new THREE.Raycaster(new THREE.Vector3(.60,y,.40),new THREE.Vector3(0,0,1),0,.15);
            const expected = axis === 'x' ? r%2===0 : r%2===1;
            if (Boolean(ray.intersectObject(stone).length) !== expected) throw new Error(`转角咬合第 ${r+1} 层异常`);
          }
          base += h;
        }
      }
      report[graphic][lod] = { bounds, triangles, heightZ: 20, collisionHeightM: 20 * design.zUnitM,
        ...(item.window ? { openingThroughBothFaces: true } : {}),
        ...(item.corner ? { alternatingCornerCourses: design.courseHeightsM.length } : {}),
        visibleHeightM: design.heightM, verifiedBayEnds: item.axes, cornerPivot: [0, 0, 0] };
      release(root);
    }
    if (JSON.stringify(report[graphic].high.bounds) !== JSON.stringify(report[graphic].low.bounds) ||
        report[graphic].high.triangles <= report[graphic].low.triangles) throw new Error(`0x${graphic} · LOD 尺寸或面数错误`);
  }
  return report;
}

export async function fourViews() {
  const design = await spec;
  const { renderer, scene } = renderKit();
  const { canvas: sheet, ctx } = canvas(1410, 882, '0x001A–0x0023 · 素模四视图', '统一米制比例。窗墙保留矩形通洞，转角在格角以长短石交替咬合。');
  renderer.setSize(126, 145);
  for (const [i, [graphic, item]] of Object.entries(design.items).entries()) {
    const x = 10 + i % 5 * 280, y = 85 + Math.floor(i / 5) * 393;
    card(ctx, x, y, 270, 382, `0x${graphic} · ${item.label}`);
    const root = await build(graphic, 'high', 'new', { bare: true });
    scene.add(root);
    const center = new THREE.Vector3(.19, 1.26, .19);
    const views = [[0, 0, 4], [4, 0, 0], [0, 4, 0], [0, -4, 0]];
    for (const [j, pos] of views.entries()) {
      const cx = x + 8 + (j % 2) * 130, cy = y + 39 + Math.floor(j / 2) * 156;
      const zoom = 1.50, side = zoom * 126 / 145;
      const camera = new THREE.OrthographicCamera(-side, side, zoom, -zoom, .05, 12);
      camera.position.copy(center).add(new THREE.Vector3(...pos));
      if (j > 1) camera.up.set(0, 0, j === 2 ? -1 : 1);
      camera.lookAt(center);
      renderer.render(scene, camera);
      ctx.drawImage(renderer.domElement, cx, cy);
      ctx.font = '14px system-ui';
      ctx.fillStyle = '#c9d3c8';
      ctx.fillText(['正视', '侧视', '顶视', '底视'][j], cx + 5, cy + 145);
    }
    scene.remove(root);
    release(root);
  }
  renderer.dispose();
  return png(sheet);
}

const loadImage = url => new Promise((resolve, reject) => {
  const image = new Image();
  image.onload = () => resolve(image);
  image.onerror = reject;
  image.src = url.href;
});

export async function compare(graphic, bare = false) {
  const design = await spec;
  const item = design.items[graphic];
  const source = await loadImage(new URL(`source/${graphic}.png`, output));
  const { renderer, scene } = renderKit();
  const { framePx: [w, h], anchorPx: [ax, ay], magnification: m } = comparison;
  const camera = modelCamera(w, h, w / 2 - ax, h / 2 - ay);
  renderer.setSize(w * m, h * m);
  const outputHeight = bare ? 714 : 1356;
  const { canvas: sheet, ctx } = canvas(928, outputHeight, `0x${graphic} ${item.label} · ${bare ? '素模回投' : '同视角对照'}`,
    `TileData ${20} Z，模型可见高 ${design.heightM.toFixed(3)} m。原图保留原有像素与明暗。`);
  const states = bare ? ['new'] : ['aged','new'];
  const loader = new GLTFLoader();
  for (const [row, state] of states.entries()) {
    const y = 81 + row * 633;
    for (const column of [0, 1, 2]) {
      const x = 18 + column * 299;
      const suffix = state === 'aged' ? '陈旧' : '崭新';
      card(ctx, x, y, 290, 620,
        column === 0 ? 'UO 原图' : column === 1 ? (bare ? '旧版模型' : `旧版 · ${suffix}`) : (bare ? '新版素模' : `新版 · ${suffix}`));
      if (!column) {
        ctx.imageSmoothingEnabled = false;
        ctx.drawImage(source, x + 8 + (ax - source.width / 2) * m,
          y + 34 + (ay - source.height + 22) * m, source.width * m, source.height * m);
        ctx.imageSmoothingEnabled = true;
        continue;
      }
      const isBare = bare && column === 2;
      const url = column === 1 ? previousURL(graphic, 'high', state) :
        new URL(`models/${graphic}-ortho-v2-threejs-high-${state}.glb`, output);
      const model = isBare ? await build(graphic, 'high', 'new', { bare: true }) : (await loader.loadAsync(url.href)).scene;
      scene.add(model);
      renderer.render(scene, camera);
      ctx.drawImage(renderer.domElement, x + 8, y + 34);
      scene.remove(model);
      if (isBare) release(model);
      else disposeGLB(model);
    }
  }
  renderer.dispose();
  return png(sheet);
}
