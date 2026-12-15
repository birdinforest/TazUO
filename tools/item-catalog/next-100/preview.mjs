import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue, uoHueSwatch } from '../../house-3d/component-hue.mjs';

const $ = id => document.getElementById(id);
const [stage, status, graphic, lod, condition, family, color, exportButton] =
  ['stage', 'status', 'graphic', 'lod', 'condition', 'family', 'color', 'export'].map($);
const rootUrl = new URL('../../../art/item/', location.href);
const roleLabels = {
  ankh: '安卡半件', corner: '转角', wall: '直墙', post: '柱',
  'leading-stud': '前缘立柱', 'trailing-stud': '后缘立柱', window: '窗',
  'arrow-loop': '箭孔', 'arch-corner': '转角拱件', 'arch-leg': '拱脚',
  'arch-head': '拱顶', coping: '压顶',
};

function dispose(model, baseMaterials, dyed = []) {
  if (!model) return;
  model.removeFromParent();
  const textures = new Set();
  for (const material of baseMaterials) {
    for (const texture of [material.map, material.normalMap, material.roughnessMap, material.aoMap, material.metalnessMap]) {
      if (texture) textures.add(texture);
    }
    material.dispose();
  }
  for (const material of dyed) {
    if (material.map && !textures.has(material.map)) textures.add(material.map);
    material.dispose();
  }
  for (const texture of textures) texture.dispose();
  model.traverse(node => { if (node.isMesh) node.geometry.dispose(); });
}

try {
  const response = await fetch(new URL('next-100-v1/manifest.json', rootUrl));
  if (!response.ok) throw new Error('本机第二批制作包缺失。');
  const { items } = await response.json();
  for (const [id, item] of Object.entries(items)) {
    graphic.add(new Option(`0x${id} · ${item.name} · ${roleLabels[item.role]}`, id));
  }
  graphic.value = '0022';
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  stage.append(renderer.domElement);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#303b36');
  const room = new RoomEnvironment();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(room, .05, .1, 30, { size: 128 }).texture;
  pmrem.dispose();
  room.dispose();
  scene.environmentIntensity = .48;
  scene.add(new THREE.HemisphereLight('#f1f1eb', '#80705c', .65));
  const key = new THREE.DirectionalLight('#fff0d7', 2.45);
  key.position.set(3, 2, 4);
  scene.add(key);
  const camera = new THREE.PerspectiveCamera(35, 1, .01, 100);
  const controls = new OrbitControls(camera, renderer.domElement);
  const loader = new GLTFLoader();
  const render = () => renderer.render(scene, camera);
  controls.addEventListener('change', render);
  const resize = () => {
    camera.aspect = stage.clientWidth / stage.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(stage.clientWidth, stage.clientHeight);
    render();
  };
  new ResizeObserver(resize).observe(stage);

  let current, baseline, activeVariant, serial = 0;
  let tinted = [];
  function recolor() {
    if (!current) return;
    for (const [mesh, original] of baseline) mesh.material = original;
    for (const material of tinted) material.dispose();
    tinted = applyComponentHue(current, family.value, color.value);
    render();
    status.textContent = family.value && !tinted.length ? '当前构件没有此类可染色表面。' :
      `${activeVariant.triangles.toLocaleString()} 个三角面 · ${activeVariant.texturePx} px PBR`;
  }
  async function load(refit) {
    const request = ++serial;
    const variant = items[graphic.value].variants.find(v => v.lod === lod.value && v.condition === condition.value);
    exportButton.disabled = true;
    status.textContent = '正在载入模型…';
    const gltf = await loader.loadAsync(new URL(variant.path, rootUrl).href).catch(error => {
      if (request === serial) status.textContent = error.message || '无法载入此模型';
    });
    if (!gltf) return;
    const originals = new Map();
    gltf.scene.traverse(node => { if (node.isMesh) originals.set(node, node.material); });
    if (request !== serial) {
      dispose(gltf.scene, new Set(originals.values()));
      return;
    }
    if (current) dispose(current, new Set(baseline.values()), tinted);
    tinted = [];
    current = gltf.scene;
    baseline = originals;
    activeVariant = variant;
    scene.add(current);
    if (refit) {
      const sphere = new THREE.Box3().setFromObject(current).getBoundingSphere(new THREE.Sphere());
      controls.target.copy(sphere.center);
      camera.position.copy(sphere.center).addScaledVector(new THREE.Vector3(1.7, .82, 2).normalize(),
        sphere.radius * (camera.aspect < 1 ? 4.9 / camera.aspect : 4.9));
      controls.update();
    }
    recolor();
    exportButton.disabled = false;
  }

  graphic.disabled = false;
  graphic.addEventListener('change', () => load(true));
  for (const input of [lod, condition]) input.addEventListener('change', () => load(false));
  for (const input of [family, color]) input.addEventListener('change', recolor);
  $('hue-apply').addEventListener('click', async () => {
    try {
      const file = $('hue-file').files[0];
      if (!file) throw new Error('请选择本机 hues.mul。');
      color.value = uoHueSwatch(await file.arrayBuffer(), $('hue-id').value);
      if (!family.value) family.value = items[graphic.value].family === 'wood' ? 'wood' : 'stone';
      recolor();
    } catch (error) {
      status.textContent = error.message;
    }
  });
  exportButton.addEventListener('click', async () => {
    exportButton.disabled = true;
    let url;
    try {
      const filename = activeVariant.filename;
      if (tinted.length) {
        const bytes = await new GLTFExporter().parseAsync(current, { binary: true });
        url = URL.createObjectURL(new Blob([bytes], { type: 'model/gltf-binary' }));
      }
      const link = document.createElement('a');
      link.href = url ?? new URL(activeVariant.path, rootUrl).href;
      link.download = url ? filename.replace('.glb', '-hue.glb') : filename;
      link.click();
      if (url) setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (error) {
      status.textContent = error.message;
    } finally {
      exportButton.disabled = false;
    }
  });
  resize();
  await load(true);
} catch (error) {
  status.textContent = error.message;
}
