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

const formLabel = form => ({bay:'平墙',corner:'转角墙',pier:'独立柱',archCorner:'转角拱脚',archLeg:'拱脚',archHead:'悬空拱头',window:'拱窗',plinth:'带基脚墙',coping:'压顶',relief:'浮雕压顶'})[form];

const png = canvas => canvas.toDataURL('image/png').split(',')[1];

export async function checkGeometry(ids) {
  const design = await spec;
  const report = {};
  for (const [graphic, item] of Object.entries(design.items).filter(([id])=>!ids || ids.includes(id))) {
    report[graphic] = {};
    for (const lod of ['high', 'low']) {
      const root = await build(graphic, lod, 'new', { bare: true });
      root.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(root);
      const bounds = [box.min, box.max].map(point => point.toArray().map(num => Number(num.toFixed(6))));
      if (Math.abs(bounds[0][1]-(item.minY??0))>.006 || Math.abs(bounds[1][1]-item.height)>.006) throw new Error(`0x${graphic} · 支承或可见高度不符 ${JSON.stringify(bounds)}`);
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
      if (['corner','bay','plinth','relief','coping','window'].includes(item.form)) {
        for (const axis of item.axes) {
          for (const span of [-.574, .574]) {
            const origin = axis === 'x' ? [span, item.form==='window'?item.sill*.50:item.height*.50, 1.6] : [1.6, item.form==='window'?item.sill*.50:item.height*.50, span];
            const direction = axis === 'x' ? [0, 0, -1] : [-1, 0, 0];
            const ray = new THREE.Raycaster(new THREE.Vector3(...origin), new THREE.Vector3(...direction));
            if (!ray.intersectObject(root, true).length) throw new Error(`0x${graphic} · 格端存在可见空隙`);
          }
        }
      }
      if (['corner','pier','archCorner'].includes(item.form)) {
        const floor = new THREE.Raycaster(new THREE.Vector3(.58, -.30, .58), new THREE.Vector3(0, 1, 0))
          .intersectObject(root, true)[0];
        if (!floor || floor.point.y > 1e-6) throw new Error(`0x${graphic} · 木柱未落地`);
      }
      if (item.form==='window') {
        const axis = item.axes[0];
        for (const sign of [-1, 1]) {
          for (const horizontal of [-.14, 0, .14]) for (const vertical of [item.sill+.045, item.spring-.05, item.spring+.11]) {
            const origin = axis === 'x' ? [horizontal, vertical, .58+sign] : [.58+sign, vertical, horizontal];
            const direction = axis === 'x' ? [0, 0, -sign] : [-sign, 0, 0];
            const ray = new THREE.Raycaster(new THREE.Vector3(...origin), new THREE.Vector3(...direction));
            if (ray.intersectObject(root,true).length) throw new Error(`0x${graphic} · 窗洞被阻挡`);
          }
        }
      }
      if (item.form==='archHead' || item.form==='archLeg' || item.form==='archCorner') {
        for(const axis of item.axes){
          const origin = axis==='x' ? [-.18,.38,1.6] : [1.6,.38,-.18];
          const direction = axis==='x' ? [0,0,-1] : [-1,0,0];
          if(new THREE.Raycaster(new THREE.Vector3(...origin),new THREE.Vector3(...direction))
            .intersectObject(root,true).length) throw new Error(`0x${graphic} · 拱下净空被阻挡`);
        }
      }
      report[graphic][lod] = { bounds, triangles, heightZ: item.heightZ, collisionHeightM: item.heightZ * design.zUnitM,
        ...(item.form==='window' ? { openingThroughBothFaces: true } : {}),
        ...(item.form.startsWith('arch') ? { archClearance: true } : {}),
        visibleHeightM: item.height, anchor: [0, 0, 0] };
      release(root);
    }
    if (report[graphic].high.bounds.flat().some((v,i)=>Math.abs(v-report[graphic].low.bounds.flat()[i])>.027) ||
        report[graphic].high.triangles <= report[graphic].low.triangles) throw new Error(`0x${graphic} · LOD 尺寸或面数错误`);
  }
  return report;
}

export async function fourViews(ids) {
  const design = await spec;
  const { renderer, scene } = renderKit();
  const { canvas: sheet, ctx } = canvas(1410, 882, '0x0024–0x0055 · 素模四视图', '统一米制比例。拱头保留悬空挂点，窗和拱下保留净空。');
  renderer.setSize(126, 145);
  for (const [i, [graphic, item]] of Object.entries(design.items).filter(([id])=>ids.includes(id)).entries()) {
    const x = 10 + i % 5 * 280, y = 85 + Math.floor(i / 5) * 393;
    card(ctx, x, y, 270, 382, `0x${graphic} · ${formLabel(item.form)}`);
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
  const { canvas: sheet, ctx } = canvas(928, outputHeight, `0x${graphic} ${formLabel(item.form)} · ${bare ? '素模回投' : '同视角对照'}`,
    `TileData ${item.heightZ} Z，可见范围 ${(item.minY??0).toFixed(2)}–${item.height.toFixed(2)} m。原图保留原有明暗。`);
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
