import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { uoHueSwatch } from '../../house-3d/component-hue.mjs';
import { buildItem, disposeItem, exportItem, spec } from './three-item.mjs';

const stage = document.querySelector('#item-stage');
const status = document.querySelector('#status');
const button = document.querySelector('#export');
const graphic = document.querySelector('#graphic');
const lod = document.querySelector('#lod');
const condition = document.querySelector('#condition');
const hue = document.querySelector('#hue-family');
const color = document.querySelector('#hue-color');
for (const [id, item] of Object.entries(spec.items)) graphic.add(new Option(`0x${id} · ${item.label}`, id));
graphic.value = '0003';

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
stage.append(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color('#303b36');
const generator = new THREE.PMREMGenerator(renderer);
const room = new RoomEnvironment();
scene.environment = generator.fromScene(room, .05, .1, 30, { size: 128 }).texture;
room.dispose();
generator.dispose();
scene.environmentIntensity = .48;
scene.add(new THREE.HemisphereLight('#eff1ec', '#72665b', .75));
const key = new THREE.DirectionalLight('#ffe8c7', 2.5);
key.position.set(2.4, 1.8, 3);
scene.add(key);
const camera = new THREE.PerspectiveCamera(32, 1, .01, 120);
const controls = new OrbitControls(camera, renderer.domElement);
const render = () => renderer.render(scene, camera);
controls.addEventListener('change', render);
const resize = () => {
  camera.aspect = stage.clientWidth / stage.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(stage.clientWidth, stage.clientHeight);
  render();
};
new ResizeObserver(resize).observe(stage);

let current, request = 0;
const variant = () => [graphic.value, lod.value, condition.value, { family: hue.value, color: color.value }];
async function show(refit) {
  const number = ++request;
  button.disabled = true;
  try {
    const [id, detail, patina, options] = variant();
    const marker = spec.items[id].kind === 'marker';
    const model = await buildItem(id, detail, patina, { ...options, showMarker: marker });
    if (number !== request) {
      disposeItem(model);
      return;
    }
    current?.removeFromParent();
    disposeItem(current);
    current = model;
    scene.add(model);
    hue.disabled = marker;
    color.disabled = marker || !hue.value;
    if (refit) {
      const bounds = new THREE.Box3().setFromObject(model).getBoundingSphere(new THREE.Sphere());
      controls.target.copy(bounds.center);
      camera.position.copy(bounds.center).addScaledVector(new THREE.Vector3(1, .72, 1.8).normalize(), bounds.radius * 4.1);
      controls.update();
    }
    render();
    status.textContent = marker ? '仅在预览中显示编辑标记，导出的占位件不可见。' : '';
    button.disabled = false;
  } catch (error) {
    if (number === request) status.textContent = error.message;
  }
}
graphic.addEventListener('change', () => show(true));
for (const selector of [lod, condition, hue, color]) selector.addEventListener('change', () => show(false));
document.querySelector('#hue-apply').addEventListener('click', async () => {
  const file = document.querySelector('#hue-file').files[0];
  try {
    if (!file) throw new Error('请选择本机 hues.mul。');
    if (spec.items[graphic.value].kind === 'marker') throw new Error('编辑占位件没有可染色的运行时表面。');
    color.value = uoHueSwatch(await file.arrayBuffer(), document.querySelector('#hue-id').value);
    if (!hue.value) hue.value = 'stone';
    await show(false);
  } catch (error) {
    status.textContent = error.message;
  }
});
button.addEventListener('click', async () => {
  button.disabled = true;
  try {
    const [id, detail, patina, options] = variant();
    const bytes = await exportItem(id, detail, patina, options);
    const url = URL.createObjectURL(new Blob([bytes], { type: 'model/gltf-binary' }));
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `${id}-threejs-${detail}-${patina}.glb`;
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});
resize();
await show(true);
