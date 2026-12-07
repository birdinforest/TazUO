import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { uoHueSwatch } from '../../house-3d/component-hue.mjs';
import { buildModel, exportModel } from './model.mjs';

const byId = id => document.getElementById(id);
const [stage, lod, condition, pair, color, dye, status, download] =
  ['stage', 'lod', 'condition', 'pair', 'color', 'dye', 'status', 'export'].map(byId);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
stage.append(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color('#252e2c');
const pmrem = new THREE.PMREMGenerator(renderer);
const room = new RoomEnvironment();
scene.environment = pmrem.fromScene(room, .04).texture;
scene.environmentIntensity = .44;
room.dispose();
pmrem.dispose();
const sun = new THREE.DirectionalLight('#ffebcf', 2.35);
sun.position.set(2.4, 3.2, 1);
scene.add(sun, new THREE.HemisphereLight('#c7d9e3', '#554434', 1));
const camera = new THREE.PerspectiveCamera(32, 1, .01, 30);
const orbit = new OrbitControls(camera, renderer.domElement);
orbit.minDistance = .38;
orbit.maxDistance = 7;
orbit.addEventListener('change', render);

function render() {
  renderer.render(scene, camera);
}

function reset() {
  camera.position.set(2.6, 1.7, -1.3);
  orbit.target.set(0, .75, 0);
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

let shown, revision = 0;
const hue = () => dye.checked && condition.value !== 'bare' ? color.value : '';
function release(model) {
  model.children[0].geometry.dispose();
  if (model.userData.hue || model.userData.condition === 'bare') model.children[0].material.dispose();
}

async function update() {
  const next = ++revision;
  const bare = condition.value === 'bare';
  const swatch = hue();
  download.disabled = true;
  try {
    const model = await buildModel(lod.value, bare ? 'new' : condition.value, swatch, bare);
    if (bare) model.userData.condition = 'bare';
    if (next !== revision) {
      release(model);
      return;
    }
    if (shown) {
      scene.remove(shown);
      release(shown);
    }
    if (pair.value === 'pair') {
      const mirror = model.children[0].clone();
      mirror.scale.x = -1;
      model.add(mirror);
    }
    scene.add(model);
    shown = model;
    render();
    status.textContent = `${model.children[0].geometry.attributes.position.count / 3} 面／单件${pair.value === 'pair' ? ' · 对侧为镜像试拼' : ''}`;
    download.disabled = bare;
  } catch (error) {
    if (next === revision) status.textContent = error.message;
  }
}

for (const input of [lod, condition, pair, color, dye]) input.addEventListener('change', update);
byId('hue-apply').addEventListener('click', async () => {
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
  const selectedLod = lod.value, selectedCondition = condition.value, swatch = hue();
  download.disabled = true;
  try {
    const payload = await exportModel(selectedLod, selectedCondition, swatch);
    const url = URL.createObjectURL(new Blob([payload], { type: 'model/gltf-binary' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = `0005-ortho-v2-threejs-${selectedLod}-${selectedCondition}${swatch ? '-' + swatch.slice(1) : ''}.glb`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 500);
  } catch (error) {
    status.textContent = error.message;
  } finally {
    download.disabled = condition.value === 'bare';
  }
});

reset();
update();
