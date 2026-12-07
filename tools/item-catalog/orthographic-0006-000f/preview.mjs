import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { uoHueSwatch } from '../../house-3d/component-hue.mjs';
import { build, exportModel, release, spec, cornerOutput, woodworkOutput } from './model.mjs';

const byId = id => document.getElementById(id);
const [item, lod, condition, revision, color, dye, stage, status, download] =
  ['item', 'lod', 'condition', 'revision', 'color', 'dye', 'stage', 'status', 'export'].map(byId);
const design = await spec;
for (const [graphic, data] of Object.entries(design.items)) item.add(new Option(`0x${graphic} · ${data.label}`, graphic));
const requested = new URLSearchParams(location.search).get('graphic')?.toUpperCase();
item.value = requested in design.items ? requested : '0006';
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
stage.append(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color('#27312e');
const env = new RoomEnvironment(), pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(env, .03).texture;
scene.environmentIntensity = .62;
env.dispose();
pmrem.dispose();
const sun = new THREE.DirectionalLight('#fff1d9', 2.7);
sun.position.set(3.2, 4.5, 6);
scene.add(sun, new THREE.HemisphereLight('#dbe7ef', '#695447', 1.2));
const camera = new THREE.PerspectiveCamera(33, 1, .02, 40);
const orbit = new OrbitControls(camera, renderer.domElement);
orbit.minDistance = .55;
orbit.maxDistance = 10;
const render = () => renderer.render(scene, camera);
orbit.addEventListener('change', render);

function reset() {
  camera.position.set(3.55, 2.9, 4.1);
  orbit.target.set(.2, 1.24, .2);
  orbit.update();
  render();
}
new ResizeObserver(() => {
  renderer.setSize(stage.clientWidth, stage.clientHeight);
  camera.aspect = stage.clientWidth / stage.clientHeight;
  camera.updateProjectionMatrix();
  render();
}).observe(stage);
byId('reset').addEventListener('click', reset);

let shown, sequence = 0;
const hue = () => dye.checked && condition.value !== 'bare' ? color.value : '';
const legacy = () => revision.value === 'legacy';
async function update() {
  const current = ++sequence, bare = condition.value === 'bare';
  const comparison = byId('comparison');
  const url = item.value === '0006' ? new URL('comparison.png', cornerOutput) :
    new URL(`comparisons/${item.value}.png`, woodworkOutput);
  if (comparison.href !== url.href) {
    comparison.href = url.href;
    comparison.firstElementChild.src = url.href;
  }
  revision.disabled = bare;
  download.disabled = true;
  try {
    const model = await build(item.value, lod.value, bare ? 'new' : condition.value, { bare, hue: hue(), legacy: legacy() });
    if (current !== sequence) return release(model);
    if (shown) {
      scene.remove(shown);
      release(shown);
    }
    scene.add(model);
    shown = model;
    render();
    status.textContent = `0x${item.value} · ${model.children.reduce((sum, child) => sum + child.geometry.attributes.position.count / 3, 0)} 三角面`;
    download.disabled = bare;
  } catch (error) {
    if (current === sequence) status.textContent = error.message;
  }
}
for (const control of [item, lod, condition, revision, color, dye]) control.addEventListener('change', update);
byId('palette').addEventListener('click', async () => {
  try {
    const file = byId('hue-file').files[0];
    if (!file) throw new Error('请选择本机 hues.mul。');
    color.value = uoHueSwatch(await file.arrayBuffer(), byId('hue-id').value);
    dye.checked = true;
    await update();
  } catch (error) {
    status.textContent = error.message;
  }
});
download.addEventListener('click', async () => {
  const [graphic, tier, state, shift] = [item.value, lod.value, condition.value, hue()];
  const original = legacy();
  download.disabled = true;
  try {
    const bytes = await exportModel(graphic, tier, state, shift, original);
    const url = URL.createObjectURL(new Blob([bytes], { type: 'model/gltf-binary' }));
    const link = document.createElement('a');
    link.href = url;
    const version = original ? 'ortho-v2' : 'material-v3';
    link.download = `${graphic}-${version}-threejs-${tier}-${state}${shift ? '-' + shift.slice(1) : ''}.glb`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 750);
  } catch (error) {
    status.textContent = error.message;
  } finally {
    download.disabled = condition.value === 'bare';
  }
});
reset();
update();
