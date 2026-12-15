import * as THREE from 'three';
import { modelCamera } from '../../house-3d/map-building.mjs';
import { build, output, release, spec } from './model.mjs';

function check(ok, message) {
  if (!ok) throw new Error(message);
}

const dimensions = model => {
  const bounds = new THREE.Box3().setFromObject(model);
  const round = point => point.toArray().map(n => Math.round(n * 1e6) / 1e6);
  return { min: round(bounds.min), max: round(bounds.max) };
};

export async function inspect() {
  const design = await spec;
  const report = {};
  for (const [graphic, item] of Object.entries(design.items)) {
    report[graphic] = {};
    for (const lod of ['high', 'low']) {
      const model = await build(graphic, lod, 'new', { bare: true });
      model.updateMatrixWorld(true);
      const bounds = dimensions(model);
      check(bounds.min[1] === 0 && bounds.max[1] === 2.52, `${graphic}: 地面或顶面超界`);
      const expectedPost = item.post ? item.post.map(n => n * design.tileM / 2) : null;
      const cast = (x, y, z, direction) => new THREE.Raycaster(new THREE.Vector3(x, y, z), direction)
        .intersectObject(model, true).length > 0;
      if (expectedPost) check(cast(expectedPost[0], -.4, expectedPost[1], new THREE.Vector3(0, 1, 0)), `${graphic}: 木柱未落地`);
      for (const axis of item.bays) {
        function hit(span, y, front) {
          const sign = front ? 1 : -1;
          return axis === 'x' ? cast(span, y, .58 + sign, new THREE.Vector3(0, 0, -sign)) :
            cast(.58 + sign, y, span, new THREE.Vector3(-sign, 0, 0));
        }
        for (const front of [true, false]) {
          for (const span of [-.576, .576]) check(hit(span, .53, front), `${graphic}: 墙端存在可见缝隙`);
          if (!item.window) continue;
          for (const span of [-.12, .12]) for (const y of [1.20, 1.60]) {
            check(!hit(span, y, front), `${graphic}: 四格窗有阻挡`);
          }
          check(hit(0, 1.24, front) && hit(.14, (design.windowM.bottom + design.windowM.top) / 2, front),
            `${graphic}: 窗格分隔缺失`);
        }
      }
      let triangles = 0;
      const p = new THREE.Vector3(), q = new THREE.Vector3(), r = new THREE.Vector3();
      for (const { geometry } of model.children) {
        const { position, normal, uv } = geometry.attributes;
        check(position.count % 3 === 0 && position.count === normal.count && position.count === uv.count, `${graphic}: 顶点属性异常`);
        for (let i = 0; i < position.count; i += 3) {
          p.fromBufferAttribute(position, i);
          q.fromBufferAttribute(position, i + 1);
          r.fromBufferAttribute(position, i + 2);
          check(q.sub(p).cross(r.sub(p)).lengthSq() > 1e-14, `${graphic}: 退化面`);
        }
        triangles += position.count / 3;
      }
      report[graphic][lod] = { bounds, triangles, supportY: 0, bayEndsOpaque: Boolean(item.bays.length),
        ...(item.window ? { openPanes: 4, testedFromBothSides: true } : {}) };
      release(model);
    }
    check(JSON.stringify(report[graphic].high.bounds) === JSON.stringify(report[graphic].low.bounds), `${graphic}: LOD 边界不一致`);
  }
  return report;
}

const readImage = url => new Promise((resolve, reject) => {
  const image = new Image();
  image.onload = () => resolve(image);
  image.onerror = reject;
  image.src = url.href;
});

function sheet(width, height) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#24312d';
  ctx.fillRect(0, 0, width, height);
  return { canvas, ctx };
}

export async function comparisons(source) {
  const design = await spec;
  const cells = Object.entries(design.items);
  const original = await Promise.all(cells.map(([id]) => readImage(new URL(`source/${id}.png`, output))));
  const repro = sheet(1410, 876), views = sheet(1410, 790), materials = source ? null : sheet(1410, 876);
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: true });
  const scene = new THREE.Scene();
  const key = new THREE.DirectionalLight('#fff3df', 1.9);
  key.position.set(-3, 5, 5);
  scene.add(key, new THREE.HemisphereLight('#eeeade', '#705745', 1.65));
  const captions = ['正视', '侧视', '顶视', '底视'];

  function card(context, x, y, width, height, title) {
    context.fillStyle = '#192421';
    context.fillRect(x, y, width, height);
    context.fillStyle = '#eee7d4';
    context.font = '15px system-ui';
    context.fillText(title, x + 10, y + 22);
  }
  function view(axis, box, centerX, centerY) {
    const position = [[0, 0, 5], [5, 0, 0], [0, 5, 0], [0, -5, 0]][axis];
    const center = new THREE.Vector3(centerX, centerY, .23);
    const camera = new THREE.OrthographicCamera(-box, box, box, -box, .1, 10);
    camera.position.copy(center).add(new THREE.Vector3(...position));
    if (axis > 1) camera.up.set(0, 0, axis === 2 ? -1 : 1);
    camera.lookAt(center);
    return camera;
  }
  for (const [i, [id, item]] of cells.entries()) {
    const x = 10 + i % 5 * 280, y = 10 + Math.floor(i / 5) * 433;
    const title = `0x${id} · ${item.label}`;
    if (source) {
      card(repro.ctx, x, y, 270, 420, title);
      const model = await build(id, 'high', 'new', { bare: true });
      scene.add(model);
      const image = original[i], scale = 2.6, frameW = 50, frameH = 112;
      const ux = 25, uy = 87;
      // Keep both panels on the same native-pixel scale and align their map anchor.
      const camera = modelCamera(frameW, frameH, frameW / 2 - ux, frameH / 2 - uy);
      renderer.setSize(Math.ceil(frameW * scale), Math.ceil(frameH * scale));
      renderer.render(scene, camera);
      repro.ctx.imageSmoothingEnabled = false;
      repro.ctx.drawImage(image, x + 10 + (ux - image.width / 2) * scale,
        y + 36 + (uy - (image.height - 22)) * scale, image.width * scale, image.height * scale);
      repro.ctx.imageSmoothingEnabled = true;
      repro.ctx.drawImage(renderer.domElement, x + 138, y + 36);
      repro.ctx.fillStyle = '#c2cbbb';
      repro.ctx.fillText('原图', x + 40, y + 351);
      repro.ctx.fillText('素模', x + 178, y + 351);
      repro.ctx.fillText('共用地图挂点与像素比例', x + 10, y + 385);

      const oy = 10 + Math.floor(i / 5) * 392;
      card(views.ctx, x, oy, 270, 380, title);
      renderer.setSize(117, 142);
      const axes = [0, 1, 2, 3];
      for (const axis of axes) {
        const cx = x + axis % 2 * 129 + 8, cy = oy + 33 + Math.floor(axis / 2) * 161;
        const cameraView = view(axis, 1.50, .22, 1.26);
        // Each panel uses identical world scale; compensate the rectangular panel ratio.
        cameraView.left *= 117 / 142;
        cameraView.right *= 117 / 142;
        cameraView.updateProjectionMatrix();
        renderer.render(scene, cameraView);
        views.ctx.drawImage(renderer.domElement, cx, cy);
        views.ctx.fillStyle = '#c2cbbb';
        views.ctx.fillText(captions[axis], cx + 5, cy + 154);
      }
      scene.remove(model);
      release(model);
    } else {
      card(materials.ctx, x, y, 270, 420, title);
      renderer.setSize(125, 278);
      for (const [j, condition] of ['new', 'aged'].entries()) {
        const model = await build(id, 'high', condition, { legacy: true });
        scene.add(model);
        const camera = modelCamera(56, 114, 0, -32);
        renderer.render(scene, camera);
        materials.ctx.drawImage(renderer.domElement, x + 9 + j * 128, y + 35);
        materials.ctx.fillStyle = '#c2cbbb';
        materials.ctx.fillText(condition === 'new' ? '崭新' : '陈旧', x + 45 + j * 128, y + 353);
        scene.remove(model);
        release(model);
      }
    }
  }
  renderer.dispose();
  const png = canvas => canvas.toDataURL().split(',')[1];
  return source ? { reprojection: png(repro.canvas), 'four-views': png(views.canvas) } :
    { materials: png(materials.canvas) };
}
