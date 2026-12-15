import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { modelCamera } from '../../house-3d/map-building.mjs';
import { build, release, output, cornerOutput, woodworkOutput, spec } from './model.mjs';

export const compareSettings = {
  framePx: [54, 114], anchorPx: [27, 87], magnification: 5,
  directional: { color: '#fff3df', intensity: 1.9, position: [-3, 5, 5] },
  hemisphere: { sky: '#eeeade', ground: '#705745', intensity: 1.65 },
  toneMapping: 'NoToneMapping', sourceLighting: 'Original sprite lighting baked into the art',
};

const fileName = (graphic, version, lod, condition) => `${graphic}-${version}-threejs-${lod}-${condition}.glb`;

function readImage(url) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = reject;
    image.src = url.href;
  });
}

export async function compare({ graphic = '0006', exported = true } = {}) {
  const loader = new GLTFLoader();
  const label = (await spec).items[graphic]?.label;
  if (!label) throw new Error('没有这个构件。');
  const image = await readImage(new URL(`source/${graphic}.png`, output));
  const { framePx: [w, h], anchorPx: [ax, ay], magnification, directional, hemisphere } = compareSettings;
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setSize(w * magnification, h * magnification);
  const scene = new THREE.Scene();
  const camera = modelCamera(w, h, w / 2 - ax, h / 2 - ay);
  const key = new THREE.DirectionalLight(directional.color, directional.intensity);
  key.position.fromArray(directional.position);
  scene.add(key, new THREE.HemisphereLight(hemisphere.sky, hemisphere.ground, hemisphere.intensity));

  const sheet = document.createElement('canvas');
  sheet.width = 926;
  sheet.height = 1356;
  const ctx = sheet.getContext('2d');
  ctx.fillStyle = '#222e2a';
  ctx.fillRect(0, 0, sheet.width, sheet.height);
  ctx.fillStyle = '#f3ead5';
  ctx.font = '26px system-ui';
  ctx.fillText(`0x${graphic} ${graphic === '0006' ? '木墙转角' : label} · 材质对照`, 23, 40);
  ctx.font = '15px system-ui';
  ctx.fillText('参考原图保留像素与原有明暗。两个 3D 版本共用投影、挂点、缩放与灯位。', 23, 65);

  for (const [row, condition] of ['aged', 'new'].entries()) {
    const state = condition === 'aged' ? '陈旧' : '崭新';
    const y = 82 + row * 633;
    for (const [column, title] of ['UO 原图', `旧版 · ${state}`, `新版 · ${state}`].entries()) {
      const x = 18 + column * 299;
      ctx.fillStyle = '#192420';
      ctx.fillRect(x, y, 292, 620);
      ctx.fillStyle = '#f3ead5';
      ctx.font = '19px system-ui';
      ctx.fillText(title, x + 13, y + 27);
      if (!column) {
        ctx.imageSmoothingEnabled = false;
        ctx.drawImage(image, x + 11 + (ax - image.width / 2) * magnification,
          y + 37 + (ay - image.height + 22) * magnification, image.width * magnification, image.height * magnification);
        ctx.imageSmoothingEnabled = true;
        continue;
      }
      const legacy = column === 1;
      const url = legacy ? new URL(`../models/item/${graphic}/${fileName(graphic, 'ortho-v2', 'high', condition)}`, output) :
        new URL(`models/${fileName(graphic, 'material-v3', 'high', condition)}`, graphic === '0006' ? cornerOutput : woodworkOutput);
      const model = exported ? (await loader.loadAsync(url.href)).scene :
        await build(graphic, 'high', condition, { legacy });
      scene.add(model);
      renderer.render(scene, camera);
      ctx.drawImage(renderer.domElement, x + 11, y + 37);
      scene.remove(model);
      if (exported) model.traverse(node => {
        if (node.isMesh) {
          node.geometry.dispose();
          const { map, normalMap, aoMap, roughnessMap, metalnessMap } = node.material;
          for (const texture of new Set([map, normalMap, aoMap, roughnessMap, metalnessMap])) texture?.dispose();
          node.material.dispose();
        }
      });
      else release(model);
    }
  }
  renderer.dispose();
  return sheet.toDataURL('image/png').split(',')[1];
}
