import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { buildHouse } from './house.mjs';
import { buildKit, components, group, loadMaterials } from './components.mjs';

const stage = document.querySelector('#stage');
const status = document.querySelector('#status');
const select = document.querySelector('#surface');
const exportButton = document.querySelector('#export');
const exportKit = document.querySelector('#export-kit');
const exportPart = document.querySelector('#export-part');
const descriptions = {
  'window-wall': '墙体分成四块灰泥填芯，完整留出窗洞。',
  'door-wall': '保留门洞与门框间隙，门扇沿独立铰链旋转。',
  casement: '窗框与窗棂之间镶嵌 12 块半透明玻璃。',
  door: '五块门板、背面横档、铁铰链和拉环均为独立几何。',
  'south-roof': '南坡木瓦逐行交错搭接，屋面下可见椽条。',
  'north-roof': '北坡从另一方向的 Skara 木瓦提取颜色，复用同一套构件。',
  shingle: '一片有厚度的劈制木瓦。屋顶以三种瓦片轮廓交错拼装。',
  footing: '两层错缝石块逐个拼出地基。',
  stairs: '两级石阶各由三块实体石块拼成。',
  floor: '每格地板由五根实体木板组成。',
  gable: '二十块裁切木板沿坡线拼接，外侧加斜梁和立柱。',
  ridge: '两块成角木板覆盖两坡交界。',
};
for (const { key, graphic, label } of components) {
  select.add(new Option(`${label} · 0x${graphic}`, key));
}
select.value = 'casement';
const uvImage = document.querySelector('#unwrapped');
uvImage.addEventListener('load', () => {
  document.querySelector('#dimensions').textContent = `${uvImage.naturalWidth} × ${uvImage.naturalHeight} px`;
});
function showSurface() {
  const { key, graphic, label, material } = components[select.selectedIndex];
  for (const [id, file, detail] of [
    ['original', `${graphic}-sprite.png`, '原版精灵'],
    ['hd', `${graphic}-hd.png`, '高清精灵'],
    ['unwrapped', `components/${material}-color.png`, '展开底色'],
  ]) {
    const image = document.getElementById(id);
    image.alt = `${label} ${detail}`;
    image.src = `./assets/${file}`;
  }
  document.querySelector('#surface-description').textContent =
    descriptions[key] ?? '立柱、横梁、斜撑和灰泥填芯分别建模，双面保留木构细节。';
}
select.addEventListener('change', showSurface);
showSurface();

try {
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  stage.append(renderer.domElement);
  renderer.domElement.addEventListener('webglcontextlost', () => {
    status.textContent = 'WebGL 连接中断。请刷新页面以重新载入模型。';
  });
  renderer.domElement.setAttribute('aria-label', '可旋转的房屋模型');
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.22;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#384743');
  scene.fog = new THREE.FogExp2('#384743', .028);
  const camera = new THREE.OrthographicCamera(-5, 5, 5, -5, .1, 90);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.minZoom = .65;
  controls.maxZoom = 3.3;
  controls.maxPolarAngle = Math.PI * .49;
  let needsRender = true;
  controls.addEventListener('change', () => { needsRender = true; });
  let viewHeight = 9.7;
  function resize() {
    const { clientWidth, clientHeight } = stage;
    if (!clientWidth || !clientHeight) return;
    const aspect = clientWidth / clientHeight;
    const halfHeight = viewHeight / 2 * Math.max(1, 1.05 / aspect);
    camera.left = -halfHeight * aspect;
    camera.right = halfHeight * aspect;
    camera.top = halfHeight;
    camera.bottom = -halfHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(clientWidth, clientHeight, false);
    needsRender = true;
  }
  new ResizeObserver(resize).observe(stage);

  scene.add(new THREE.HemisphereLight('#fff4dd', '#87948c', 2.35));
  const sun = new THREE.DirectionalLight('#fff0d5', 2.7);
  sun.position.set(-5, 10, 7);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: .5, far: 26 });
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.radius = 2.6;
  sun.shadow.normalBias = .031;
  sun.shadow.bias = -.00015;
  scene.add(sun);

  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(160, 160),
    new THREE.MeshStandardMaterial({ color: '#404f49', roughness: 1 }),
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -.012;
  ground.receiveShadow = true;
  scene.add(ground);

  const materials = await loadMaterials(renderer.capabilities.getMaxAnisotropy());
  const model = buildHouse(materials);
  scene.add(model.house);
  const buttons = [...document.querySelectorAll('[data-view]')];
  let view = 'assembled';
  let inspected = null;
  let bounds = null;
  function makeSelected() {
    const prototype = group(null, 'Component');
    const selected = components[select.selectedIndex];
    const node = selected.make(prototype, materials);
    node.name = selected.key;
    node.userData.sourceGraphic = `0x${selected.graphic}`;
    return prototype;
  }
  function resetCamera() {
    if (view === 'component') {
      bounds.getCenter(controls.target);
      const size = bounds.getSize(new THREE.Vector3());
      viewHeight = Math.max(size.length() * 1.20, .50);
      const reach = Math.max(3, size.length() * 2);
      camera.position.copy(controls.target).add(new THREE.Vector3(.48, .40, 1).multiplyScalar(reach));
      camera.zoom = 1;
    } else {
      viewHeight = 10.2;
      const targetY = view === 'exploded' ? 2.55 : view === 'interior' ? 1.36 : 2.08;
      controls.target.set(0, targetY, 0);
      camera.position.set(7.7, view === 'interior' ? 11 : 6.9, 11.2);
      camera.zoom = view === 'exploded' ? .86 : 1.12;
    }
    controls.update();
    resize();
  }
  function showView(next) {
    view = next;
    inspected?.removeFromParent();
    inspected = null;
    model.house.visible = view !== 'component';
    if (view === 'component') {
      inspected = makeSelected();
      scene.add(inspected);
      bounds = new THREE.Box3().setFromObject(inspected);
      ground.position.y = bounds.min.y - .012;
    } else {
      model.setView(view);
      ground.position.y = -.012;
    }
    renderer.shadowMap.needsUpdate = true;
    for (const button of buttons) button.setAttribute('aria-pressed', String(button.dataset.view === view));
    resetCamera();
  }
  for (const button of buttons) button.addEventListener('click', () => showView(button.dataset.view));
  select.addEventListener('change', () => showView('component'));
  document.querySelector('#reset').addEventListener('click', resetCamera);

  const downloads = [exportButton, exportKit, exportPart];
  function setDownloadAvailability(available) {
    for (const button of downloads) button.disabled = !available;
  }
  function bindDownload(button, make, filename) {
    button.addEventListener('click', async () => {
      const outputName = filename();
      setDownloadAvailability(false);
      try {
        status.textContent = '正在打包模型和贴图…';
        const data = await new GLTFExporter().parseAsync(make(), { binary: true });
        const url = URL.createObjectURL(new Blob([data], { type: 'model/gltf-binary' }));
        const link = document.createElement('a');
        link.href = url;
        link.download = outputName;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        status.textContent = '';
      } catch (error) {
        console.error(error);
        status.textContent = '导出失败，请重试。';
      } finally {
        setDownloadAvailability(true);
      }
    });
  }
  bindDownload(exportButton, () => buildHouse(materials).house, () => 'skara-timber-house-v2.glb');
  bindDownload(exportKit, () => buildKit(materials), () => 'skara-building-kit.glb');
  bindDownload(exportPart, makeSelected, () => `skara-${select.value}.glb`);

  resetCamera();
  resize();
  renderer.setAnimationLoop(() => {
    controls.update();
    if (needsRender) {
      renderer.render(scene, camera);
      needsRender = false;
    }
  });
  status.textContent = '';
  setDownloadAvailability(true);
} catch (error) {
  console.error(error);
  status.textContent = '无法载入模型。请检查 WebGL 2 和本地素材。';
}
