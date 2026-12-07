import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { assetRoot, buildHdModel, exportHdModel } from './model.mjs';

const stage = document.querySelector('#model');
const status = document.querySelector('#model-status');
const variant = document.querySelector('#variant');
const button = document.querySelector('#export');

try {
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  stage.append(renderer.domElement);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#344039');
  const room = new RoomEnvironment();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(room, .04).texture;
  scene.environmentIntensity = .41;
  room.dispose();
  pmrem.dispose();
  scene.add(new THREE.HemisphereLight('#f2eee6', '#827564', .8));
  const key = new THREE.DirectionalLight('#ffe5bc', 2.25);
  key.position.set(3, 2, 4);
  scene.add(key);
  const camera = new THREE.PerspectiveCamera(35, 1, .01, 30);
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
  let priorPromise;
  async function show(reset) {
    const token = ++request;
    const value = variant.value;
    button.disabled = true;
    try {
      if (value === 'prior') {
        priorPromise ??= new GLTFLoader().loadAsync(new URL('../models/item/0005/0005-next-100-v1-threejs-high-new.glb', assetRoot).href);
      }
      const model = value === 'prior' ? (await priorPromise).scene : await buildHdModel(value);
      if (token !== request) {
        if (value !== 'prior') model.traverse(node => { if (node.isMesh) node.geometry.dispose(); });
        return;
      }
      if (current) {
        current.removeFromParent();
        if (!current.userData.savedPrevious) current.traverse(node => { if (node.isMesh) node.geometry.dispose(); });
      }
      model.userData.savedPrevious = value === 'prior';
      current = model;
      scene.add(model);
      if (reset) {
        controls.target.set(0, .74, -.25);
        camera.position.set(2.15, 1.23, 1.3);
        controls.update();
      }
      render();
      status.textContent = value === 'prior'
        ? '上一批 Three.js 候选 · 相同灯光与机位'
        : '轮廓取自 4× 高清精灵 · 厚度沿用 Skara 规格';
      button.disabled = value === 'prior';
    } catch (error) {
      if (token === request) status.textContent = error.message;
    }
  }

  variant.addEventListener('change', () => show(false));
  button.addEventListener('click', async () => {
    const lod = variant.value;
    try {
      button.disabled = true;
      const bytes = await exportHdModel(lod);
      const url = URL.createObjectURL(new Blob([bytes], { type: 'model/gltf-binary' }));
      const link = document.createElement('a');
      link.href = url;
      link.download = `0005-hd-first-${lod}.glb`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = variant.value === 'prior';
    }
  });

  resize();
  await show(true);
} catch (error) {
  status.textContent = error.message;
}
