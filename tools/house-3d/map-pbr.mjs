import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { buildPbrBuilding } from './pbr-building.mjs';
import { referenceCamera, referenceViews } from './reference-camera.mjs';
import { furnishHouse, layerNames, interiorTexturePath, loadInteriorTextures } from './interior-layout.mjs';

const surfaceLabels = {
  south: '南坡木瓦',
  north: '北坡木瓦',
  plaster: '灰泥墙',
  oak: '橡木梁与窗框',
  floor: '老木地板',
  stone: '石基',
  quoin: '墙角砂岩',
  stair: '原色石阶',
  'stair-hue': '染色石阶',
  glass: '浅蓝窗玻璃',
};
const scanSize = matchMedia('(max-width: 760px)').matches ? 1024 : 2048;
const interiorSurfaces = {
  plaster: 'lime-render', oak: 'joinery', floor: 'old-planks', stair: 'granite', 'stair-hue': 'granite',
};
const scanGroups = { stone: 'stone', quoin: 'quoin' };
const specular = { oak: .24, floor: .28, plaster: .28, quoin: .34, stair: .39, 'stair-hue': .39 };
const interiorLabels = {
  'blue-rug': '蓝地毯', 'red-rug': '红地毯', brocade: '床罩暗纹',
  'woven-linen': '亚麻与椅面', 'cast-metal': '铸铜与铁件', 'hide-paper': '书皮与纸页',
};
const scanScale = {
  plaster: [1.73, 1.73], oak: [.30, 1.61], floor: [.46, 3.15],
  stone: [.88, .88], stair: [.76, .76], 'stair-hue': [.76, .76], quoin: [.71, .71],
};
function texturePath(key, role) {
  const root = './assets/map-building';
  if (interiorLabels[key]) return interiorTexturePath(key, role, scanSize);
  const surface = interiorSurfaces[key];
  if (surface) return interiorTexturePath(surface, role, scanSize);
  const scan = scanGroups[key];
  if (!scan) return `${root}/pbr/${key}-${role}.png`;
  return `${root}/pbr-scans/${scanSize / 1024}k/${role === 'color' ? key : scan}-${role}.webp`;
}
const selectedMaterial = document.querySelector('#material');
const channelButtons = [...document.querySelectorAll('[data-channel]')];
const texturePreview = document.querySelector('#texture');
const textureCaption = document.querySelector('#texture-caption');
let channel = 'color';
for (const [key, label] of Object.entries({ ...surfaceLabels, ...interiorLabels })) selectedMaterial.add(new Option(label, key));
function updatePreview() {
  const label = surfaceLabels[selectedMaterial.value] ?? interiorLabels[selectedMaterial.value];
  const description = {
    color: '底色 · sRGB',
    normal: '切线空间法线 · 线性',
    orm: 'R 遮蔽 · G 粗糙度 · B 金属度',
  }[channel];
  const key = selectedMaterial.value;
  texturePreview.src = texturePath(key, channel);
  texturePreview.alt = `${label} ${description}`;
  textureCaption.textContent = description;
  for (const button of channelButtons) {
    button.setAttribute('aria-pressed', String(button.dataset.channel === channel));
  }
}
texturePreview.addEventListener('load', () => {
  document.querySelector('#texture-resolution').textContent =
    `${texturePreview.naturalWidth} × ${texturePreview.naturalHeight}`;
});
selectedMaterial.addEventListener('change', updatePreview);
for (const button of channelButtons) {
  button.addEventListener('click', () => {
    channel = button.dataset.channel;
    updatePreview();
  });
}
updatePreview();

async function loadPbrMaterials(anisotropy) {
  const loader = new THREE.TextureLoader();
  const textures = new Map();
  function load(key, role) {
    const path = texturePath(key, role);
    if (!textures.has(path)) textures.set(path, loader.loadAsync(path));
    return textures.get(path);
  }
  const pairs = await Promise.all(Object.keys(surfaceLabels).map(async key => {
    const [color, normal, orm] = await Promise.all(['color', 'normal', 'orm'].map(role => load(key, role)));
    color.colorSpace = THREE.SRGBColorSpace;
    const uvGroup = key === 'glass' ? 'authored' : key === 'south' || key === 'north' ? 'shingle'
      : key === 'oak' || key === 'floor' ? 'wood' : 'mineral';
    for (const texture of [color, normal, orm]) {
      if (uvGroup !== 'authored') texture.wrapS = THREE.RepeatWrapping;
      if (uvGroup === 'wood' || uvGroup === 'mineral') texture.wrapT = THREE.RepeatWrapping;
      texture.anisotropy = Math.min(16, anisotropy);
    }
    const maps = { name: `Skara HD ${key}`, map: color, normalMap: normal,
      aoMap: orm, roughnessMap: orm, metalnessMap: orm, aoMapIntensity: .81, metalness: 0 };
    const material = key === 'glass'
      ? new THREE.MeshPhysicalMaterial({ ...maps, clearcoat: .25, clearcoatRoughness: .37,
        transparent: true, opacity: .84, depthWrite: false, side: THREE.DoubleSide,
        emissive: '#95c6d0', emissiveMap: color, emissiveIntensity: .095 })
      : new THREE.MeshPhysicalMaterial({ ...maps, specularIntensity: specular[key] ?? .5 });
    material.userData.uvGroup = uvGroup;
    if (key === 'glass') material.userData.wear = 'glass';
    if (scanScale[key]) material.userData.uvSize = scanScale[key];
    if (key === 'oak') material.color.set('#644739');
    if (key === 'stair-hue') material.color.set('#acb0a4');
    if (key === 'plaster') {
      material.normalScale.setScalar(.96);
      material.color.setRGB(1.13, 1.12, 1.10);
    }
    if (key === 'oak') material.normalScale.setScalar(1.28);
    if (key === 'floor') material.normalScale.setScalar(.74);
    // A continuous lime facade should cast from the finished surface, not the internal bay edges.
    if (key === 'plaster') material.shadowSide = THREE.FrontSide;
    return [key, material];
  }));
  const materials = Object.fromEntries(pairs);
  materials.iron = new THREE.MeshStandardMaterial({
    name: 'Forged iron door hardware', color: '#3f3730', metalness: .70, roughness: .82,
    userData: { wear: 'metal' },
  });
  for (const key of ['oak', 'floor', 'stone', 'south', 'north']) {
    materials[`${key}Tones`] = [materials[key], ...(key === 'floor' ? [.80, .91, 1.10] : [.87, .96, 1.07]).map((tone, index) => {
      const material = materials[key].clone();
      material.name = `Skara HD ${key} variant ${index + 1}`;
      material.color.multiplyScalar(tone);
      return material;
    })];
  }
  return materials;
}

const stage = document.querySelector('#stage');
const referenceFloor = new URLSearchParams(location.search).get('reference');
const referenceView = Object.hasOwn(referenceViews, referenceFloor) ? referenceViews[referenceFloor] : null;
if (referenceView) document.documentElement.classList.add('reference-capture');
const status = document.querySelector('#status');
const controlsUI = Object.fromEntries(['camera-mode', 'light-mode', 'roof', 'front-view', 'entry-view', 'camera-reset', 'animate',
  'azimuth', 'elevation', 'intensity', 'light-reset', 'raking-light'].map(id => [id, document.getElementById(id)]));
const floorButtons = [...document.querySelectorAll('[data-floor]')];
const exportButton = document.querySelector('#export-house');
const lightDefaults = { azimuth: 108, elevation: 46, intensity: 100 };

try {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: Boolean(referenceView) });
  renderer.setPixelRatio(referenceView ? 1 : Math.min(2, devicePixelRatio));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.16;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const canvas = renderer.domElement;
  canvas.setAttribute('aria-label', 'Skara 高清材质三维预览');
  canvas.addEventListener('webglcontextlost', () => {
    status.textContent = 'WebGL 连接中断，请刷新页面。';
  });
  stage.append(canvas);

  const [data, materials, interiorTextures] = await Promise.all([
    fetch('./assets/map-building/building.json').then(response => {
      if (!response.ok) throw new Error(`Map payload HTTP ${response.status}`);
      return response.json();
    }),
    loadPbrMaterials(renderer.capabilities.getMaxAnisotropy()),
    loadInteriorTextures(renderer.capabilities.getMaxAnisotropy(), scanSize),
  ]);
  const { model, frontAxis, parts } = buildPbrBuilding(data, materials, setup => furnishHouse(setup, interiorTextures));
  const layers = Object.fromEntries(Object.entries(layerNames).map(([key, name]) => [key, model.getObjectByName(name)]));
  let selectedFloor = 'upper';
  const roof = model.getObjectByName('Map roof statics');
  const bounds = new THREE.Box3().setFromObject(model);
  const center = bounds.getCenter(new THREE.Vector3());
  const extent = bounds.getSize(new THREE.Vector3());
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#3a4842');
  scene.fog = new THREE.FogExp2('#3a4842', .007);
  scene.add(model);
  const room = new RoomEnvironment();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const environment = pmrem.fromScene(room, .05, .1, 60, { size: 128 });
  room.dispose();
  pmrem.dispose();
  scene.environment = environment.texture;
  scene.environmentIntensity = .30;
  scene.add(new THREE.HemisphereLight('#cdd9e8', '#786451', .68));

  const light = new THREE.SpotLight('#fff1d9', 1200, 65, .72, .32, 2);
  light.target.position.copy(center);
  light.castShadow = true;
  light.shadow.mapSize.set(2048, 2048);
  light.shadow.camera.near = 1;
  light.shadow.normalBias = .024;
  light.shadow.bias = -.00018;
  scene.add(light, light.target);

  const candleLights = {};
  const candlePosition = new THREE.Vector3();
  for (const key of ['upperObjects', 'groundObjects']) {
    const furnishings = parts.find(part => part.name === layerNames[key]);
    const anchors = furnishings.children.filter(child => child.name === 'Brass three-branch standing candelabrum');
    candleLights[key] = anchors.filter((_, index) => index % 2 === 0).map(anchor => {
      const glow = new THREE.PointLight('#ffb875', 3.6, 3.6, 2);
      anchor.getWorldPosition(candlePosition);
      glow.position.copy(candlePosition);
      glow.position.x += Math.sign(center.x - candlePosition.x) * .10;
      glow.position.y += 1.66;
      glow.position.z += Math.sign(center.z - candlePosition.z) * .12;
      scene.add(glow);
      return glow;
    });
  }

  const ground = new THREE.Mesh(new THREE.PlaneGeometry(420, 420),
    new THREE.MeshStandardMaterial({ color: '#49584e', roughness: .96 }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(center.x, bounds.min.y - .035, center.z);
  ground.receiveShadow = true;
  scene.add(ground);

  const camera = new THREE.PerspectiveCamera(39, 1, .1, 210);
  const orbit = new OrbitControls(camera, canvas);
  let captureCamera;
  orbit.enableDamping = true;
  orbit.zoomToCursor = true;
  orbit.minDistance = 4;
  orbit.maxDistance = 83;
  orbit.maxPolarAngle = Math.PI * .493;
  let dirty = true;
  orbit.addEventListener('change', () => { dirty = true; });
  function resize() {
    if (!stage.clientWidth || !stage.clientHeight) return;
    if (referenceView) captureCamera = referenceCamera(referenceView, data.origin, stage.clientWidth, stage.clientHeight);
    camera.aspect = stage.clientWidth / stage.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(stage.clientWidth, stage.clientHeight, false);
    dirty = true;
  }
  function aimCamera(direction, target, distance) {
    orbit.enableDamping = false;
    orbit.update();
    orbit.target.copy(target);
    camera.position.copy(target).addScaledVector(direction.normalize(), distance);
    orbit.update();
    orbit.enableDamping = true;
    dirty = true;
  }
  function resetCamera() {
    const distance = extent.length() * 1.33 / Math.max(.55, Math.min(1, camera.aspect));
    if (selectedFloor === 'whole') {
      aimCamera(new THREE.Vector3(1, .92, 1.22), center.clone().add(new THREE.Vector3(0, -.95, 0)), distance);
    } else {
      const target = new THREE.Vector3(center.x, selectedFloor === 'upper' ? 3.15 : 1.30, center.z);
      aimCamera(new THREE.Vector3(1, 2.08, 1), target, distance * .955);
    }
  }
  function frontView() {
    const target = new THREE.Vector3(bounds.max.x - .7, center.y, frontAxis);
    const framing = Math.max(extent.y, extent.z / camera.aspect);
    const distance = framing * .60 / Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
    aimCamera(new THREE.Vector3(1, 0, 0), target, distance);
  }
  function entryView() {
    const target = new THREE.Vector3(bounds.max.x - 1.32, bounds.min.y + 2.55, frontAxis);
    const distance = Math.max(10.2, 8.45 / camera.aspect);
    aimCamera(new THREE.Vector3(1, .48, .68), target, distance);
  }
  new ResizeObserver(resize).observe(stage);

  const lightState = { ...lightDefaults };
  let active = false;
  let previousTime;
  let dragMode = 'camera';
  let lightDrag = null;
  function setAnimation(next) {
    active = next;
    previousTime = undefined;
    controlsUI.animate.setAttribute('aria-pressed', String(active));
    controlsUI.animate.textContent = active ? '暂停' : '环绕';
  }
  function updateLight() {
    const angle = THREE.MathUtils.degToRad(lightState.azimuth);
    const elevation = THREE.MathUtils.degToRad(lightState.elevation);
    const radius = 26;
    const horizontal = radius * Math.cos(elevation);
    light.position.copy(center).add(new THREE.Vector3(
      Math.sin(angle) * horizontal, Math.sin(elevation) * radius, Math.cos(angle) * horizontal));
    light.intensity = 1200 * lightState.intensity / 100;
    for (const [key, value] of Object.entries(lightState)) {
      controlsUI[key].value = String(Math.round(value));
      document.querySelector(`#${key}-value`).textContent = `${Math.round(value)}${key === 'intensity' ? '%' : '°'}`;
    }
    renderer.shadowMap.needsUpdate = true;
    dirty = true;
  }
  function setDragMode(mode) {
    dragMode = mode;
    stage.dataset.drag = mode;
    orbit.enabled = mode === 'camera';
    controlsUI['camera-mode'].setAttribute('aria-pressed', String(mode === 'camera'));
    controlsUI['light-mode'].setAttribute('aria-pressed', String(mode === 'light'));
    document.querySelector('#gesture').textContent = mode === 'camera'
      ? '拖动旋转 · 滚轮缩放' : '左右调方位 · 上下调高度';
  }
  for (const key of Object.keys(lightState)) {
    controlsUI[key].addEventListener('input', () => {
      setAnimation(false);
      lightState[key] = Number(controlsUI[key].value);
      updateLight();
    });
  }
  controlsUI['light-reset'].addEventListener('click', () => {
    setAnimation(false);
    Object.assign(lightState, lightDefaults);
    updateLight();
  });
  controlsUI['raking-light'].addEventListener('click', () => {
    setAnimation(false);
    Object.assign(lightState, { azimuth: 67, elevation: 26, intensity: 121 });
    updateLight();
  });
  controlsUI.animate.addEventListener('click', () => setAnimation(!active));
  controlsUI['camera-mode'].addEventListener('click', () => setDragMode('camera'));
  controlsUI['light-mode'].addEventListener('click', () => setDragMode('light'));
  controlsUI['camera-reset'].addEventListener('click', resetCamera);
  controlsUI['front-view'].addEventListener('click', frontView);
  controlsUI['entry-view'].addEventListener('click', entryView);
  function chooseFloor(floor, reset = true) {
    selectedFloor = floor;
    for (const button of floorButtons) button.setAttribute('aria-pressed', String(button.dataset.floor === floor));
    layers.upper.visible = floor !== 'ground';
    layers.groundObjects.visible = floor !== 'upper';
    layers.upperObjects.visible = floor !== 'ground';
    layers.attic.visible = roof.visible = floor === 'whole';
    for (const [key, glows] of Object.entries(candleLights)) {
      for (const glow of glows) glow.visible = layers[key].visible;
    }
    controlsUI.roof.setAttribute('aria-pressed', String(roof.visible));
    if (reset) resetCamera();
    renderer.shadowMap.needsUpdate = true;
    dirty = true;
  }
  for (const button of floorButtons) button.addEventListener('click', () => chooseFloor(button.dataset.floor));
  controlsUI.roof.addEventListener('click', () => chooseFloor(roof.visible ? 'upper' : 'whole', false));
  exportButton.addEventListener('click', async () => {
    exportButton.disabled = true;
    try {
      status.textContent = '正在打包整栋模型与材质…';
      const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js');
      const bytes = await new GLTFExporter().parseAsync(model, { binary: true, onlyVisible: false, maxTextureSize: 1024 });
      const url = URL.createObjectURL(new Blob([bytes], { type: 'model/gltf-binary' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = 'skara-wall-entrance-details.glb';
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1500);
      status.textContent = '';
    } catch (error) {
      console.error(error);
      status.textContent = '模型导出失败，请重试。';
    } finally {
      exportButton.disabled = false;
    }
  });
  canvas.addEventListener('pointerdown', event => {
    if (dragMode !== 'light' || event.button !== 0 || lightDrag) return;
    setAnimation(false);
    lightDrag = { id: event.pointerId, x: event.clientX, y: event.clientY };
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (lightDrag?.id !== event.pointerId) return;
    lightState.azimuth = THREE.MathUtils.euclideanModulo(lightState.azimuth + (event.clientX - lightDrag.x) * .57, 360);
    lightState.elevation = THREE.MathUtils.clamp(lightState.elevation - (event.clientY - lightDrag.y) * .29, 10, 85);
    lightDrag.x = event.clientX;
    lightDrag.y = event.clientY;
    updateLight();
  });
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    canvas.addEventListener(event, e => { if (lightDrag?.id === e.pointerId) lightDrag = null; });
  }

  resize();
  chooseFloor(referenceView ? referenceFloor : selectedFloor);
  updateLight();
  renderer.setAnimationLoop(time => {
    if (active) {
      const elapsed = previousTime === undefined ? 0 : Math.min(time - previousTime, 75);
      previousTime = time;
      lightState.azimuth = THREE.MathUtils.euclideanModulo(lightState.azimuth + elapsed * .023, 360);
      if (elapsed > 0) updateLight();
    }
    if (orbit.enabled) orbit.update();
    if (dirty) {
      renderer.render(scene, captureCamera ?? camera);
      dirty = false;
    }
  });

  for (const element of [...Object.values(controlsUI), ...floorButtons, exportButton]) element.disabled = false;
  status.textContent = '';
} catch (error) {
  console.error(error);
  status.textContent = '无法载入三维预览，请检查本地材质文件和 WebGL 2。';
}
