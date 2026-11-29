import * as THREE from 'three';
import { loadMapMaterials } from './map-style.mjs';
import { buildMapModel, buildSpriteScene, mapPixel, modelCamera } from './map-building.mjs';

const status = document.querySelector('#map-status');
const roofControl = document.querySelector('#roof');
const anchorsControl = document.querySelector('#anchors');
const resetControl = document.querySelector('#fit');
const stage = ['legacy', 'model'].map(id => document.getElementById(id));

function viewBounds(data) {
  const box = new THREE.Box2();
  for (const { graphic, hue, x, y, z } of data.instances) {
    const p = mapPixel(x, y, z, data.origin);
    const { rect: [, , w, h], anchor: [ax, ay] } = data.sprites[`${graphic}/${hue}`];
    box.expandByPoint(new THREE.Vector2(p.x + ax, p.y + ay));
    box.expandByPoint(new THREE.Vector2(p.x + ax + w, p.y + ay + h));
  }
  return box;
}

function spriteCamera(width, height, center) {
  const c = new THREE.OrthographicCamera(center.x - width / 2, center.x + width / 2,
    -center.y + height / 2, -center.y - height / 2, .1, 100);
  c.position.z = 20;
  return c;
}

try {
  const renderers = stage.map((element, index) => {
    const renderer = new THREE.WebGLRenderer({ antialias: index === 1 });
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setClearColor('#384743');
    element.append(renderer.domElement);
    renderer.domElement.setAttribute('aria-label', index === 0 ? '地图原版建筑精灵' : '地图 3D 构件建筑');
    renderer.domElement.addEventListener('webglcontextlost', () => {
      status.textContent = 'WebGL 连接已中断，请刷新页面。';
    });
    if (index === 1) {
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.15;
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.autoUpdate = false;
      renderer.shadowMap.needsUpdate = true;
    }
    return renderer;
  });
  const guides = stage.map(element => {
    const canvas = document.createElement('canvas');
    canvas.className = 'guide';
    canvas.setAttribute('aria-hidden', 'true');
    element.append(canvas);
    return canvas;
  });
  const [data, atlas, materials] = await Promise.all([
    fetch('./assets/map-building/building.json').then(response => {
      if (!response.ok) throw new Error(`Map payload HTTP ${response.status}`);
      return response.json();
    }),
    new THREE.TextureLoader().loadAsync('./assets/map-building/sprites.png'),
    loadMapMaterials(renderers[1].capabilities.getMaxAnisotropy()),
  ]);
  const [west, north, east, south] = data.bounds;
  document.querySelector('#map-info').textContent =
    `地图 ${data.map} · X ${west}–${east} / Y ${north}–${south} · ${data.instances.length} 条建筑静态实例`;
  const sprite = buildSpriteScene(data, atlas);
  const { model } = buildMapModel(data, materials);
  const landmarks = [
    { x: west + 1, y: north + 1, z: 0 },
    { x: 6922, y: 233, z: 25 },
    { x: 6914, y: 230, z: 60 },
    { x: 6920, y: 234, z: 48 },
  ].filter(point => data.instances.some(p => p.x === point.x && p.y === point.y && p.z === point.z));
  const roofModel = model.getObjectByName('Map roof statics');
  const scene = new THREE.Scene().add(model);
  scene.add(new THREE.HemisphereLight('#fff7ec', '#a4aca8', 1.90));
  const sun = new THREE.DirectionalLight('#fff6e8', 3.07);
  sun.position.set(-10, 14, 19);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -17, right: 17, top: 17, bottom: -17, near: 1, far: 55 });
  sun.shadow.normalBias = .023;
  sun.shadow.bias = -.00011;
  scene.add(sun);

  const bounds = viewBounds(data);
  const center = bounds.getCenter(new THREE.Vector2());
  const size = bounds.getSize(new THREE.Vector2());
  let fitScale = 0;
  let scale = 1;
  let roof = true;
  let showGuides = false;
  let pending = false;

  function drawAnchors(canvas, width, height) {
    const density = renderers[0].getPixelRatio();
    canvas.width = width * density;
    canvas.height = height * density;
    const context = canvas.getContext('2d');
    if (!showGuides) return;
    context.scale(density, density);
    context.font = '11px system-ui, sans-serif';
    context.lineWidth = 1.5;
    for (const { x, y, z } of landmarks) {
      const p = mapPixel(x, y, z, data.origin);
      const sx = width / 2 + (p.x - center.x) * scale;
      const sy = height / 2 + (p.y - center.y) * scale;
      context.strokeStyle = '#ffdb86';
      context.beginPath();
      context.moveTo(sx - 6, sy); context.lineTo(sx + 6, sy);
      context.moveTo(sx, sy - 6); context.lineTo(sx, sy + 6);
      context.stroke();
      const label = `${x}, ${y}, ${z}`;
      context.fillStyle = '#202625';
      context.fillRect(sx + 8, sy - 17, context.measureText(label).width + 6, 15);
      context.fillStyle = '#ffdb86';
      context.fillText(label, sx + 11, sy - 6);
    }
  }

  function draw() {
    pending = false;
    stage.forEach((element, i) => {
      const { clientWidth: width, clientHeight: height } = element;
      if (!width || !height) return;
      const renderer = renderers[i];
      renderer.setSize(width, height, false);
      const c = i === 0 ? spriteCamera(width / scale, height / scale, center)
        : modelCamera(width / scale, height / scale, center.x, center.y);
      renderer.render(i === 0 ? sprite.scene : scene, c);
      drawAnchors(guides[i], width, height);
    });
    document.querySelector('#zoom').textContent = `${Math.round(scale / fitScale * 100)}%`;
  }
  function redraw() {
    if (!pending) pending = !!requestAnimationFrame(draw);
  }
  function fit(reset) {
    const nextFit = Math.min(stage[0].clientWidth / (size.x * 1.10), stage[0].clientHeight / (size.y * 1.12));
    if (nextFit <= 0) return;
    scale = reset || !fitScale ? nextFit : scale / fitScale * nextFit;
    fitScale = nextFit;
    if (reset) bounds.getCenter(center);
    redraw();
  }
  const observer = new ResizeObserver(() => fit(false));
  stage.forEach(element => {
    observer.observe(element);
    let pointer = null;
    element.addEventListener('pointerdown', e => {
      if (e.button !== 0) return;
      pointer = [e.clientX, e.clientY];
      element.setPointerCapture(e.pointerId);
    });
    element.addEventListener('pointermove', e => {
      if (!pointer) return;
      center.x -= (e.clientX - pointer[0]) / scale;
      center.y -= (e.clientY - pointer[1]) / scale;
      pointer = [e.clientX, e.clientY];
      redraw();
    });
    for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      element.addEventListener(event, () => { pointer = null; });
    }
    element.addEventListener('wheel', e => {
      e.preventDefault();
      const rect = element.getBoundingClientRect();
      const mx = e.clientX - rect.left - rect.width / 2;
      const my = e.clientY - rect.top - rect.height / 2;
      const next = THREE.MathUtils.clamp(scale * Math.exp(-e.deltaY * .0015), fitScale * .5, fitScale * 5);
      center.x += mx * (1 / scale - 1 / next);
      center.y += my * (1 / scale - 1 / next);
      scale = next;
      redraw();
    }, { passive: false });
  });
  roofControl.addEventListener('click', () => {
    roof = !roof;
    sprite.roof.visible = roofModel.visible = roof;
    roofControl.setAttribute('aria-pressed', String(roof));
    renderers[1].shadowMap.needsUpdate = true;
    redraw();
  });
  anchorsControl.addEventListener('click', () => {
    showGuides = !showGuides;
    anchorsControl.setAttribute('aria-pressed', String(showGuides));
    redraw();
  });
  resetControl.addEventListener('click', () => fit(true));
  for (const button of [roofControl, anchorsControl, resetControl]) button.disabled = false;
  status.textContent = '';
  fit(true);
} catch (error) {
  console.error(error);
  status.textContent = '无法载入地图对照。请检查本地地图素材和 WebGL 2。';
}
