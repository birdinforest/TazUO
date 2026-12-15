import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { uoHueSwatch } from '../../house-3d/component-hue.mjs';
import { build, exportModel, release, spec, output } from './model.mjs';

const byId = id => document.getElementById(id);
const [item, lod, condition, color, dye, stage, status, download] =
  ['item', 'lod', 'condition', 'color', 'dye', 'stage', 'status', 'export'].map(byId);
const design = await spec;

const graphics=Object.keys(design.items).sort();
for (const graphic of graphics) item.add(new Option(`0x${graphic} · ${design.items[graphic].name}`, graphic));
const requested = new URLSearchParams(location.search).get('graphic')?.toUpperCase();
item.value = Object.hasOwn(design.items, requested) ? requested : '1F23';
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
orbit.maxDistance = 26;
const render = () => renderer.render(scene, camera);
orbit.addEventListener('change', render);

function reset() {
  const bounds=shown && new THREE.Box3().setFromObject(shown);
  const center=bounds ? bounds.getCenter(new THREE.Vector3()) : new THREE.Vector3();
  const span=bounds ? Math.max(.33,bounds.getSize(new THREE.Vector3()).length()) : 2;
  orbit.target.copy(center);
  camera.position.copy(center).addScaledVector(new THREE.Vector3(1,.92,1.31),span*1.17);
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

const loader=new GLTFLoader();
let shown, framedGraphic, sequence = 0;
const modelFile=(graphic,tier,state)=>new URL(`models/${graphic}-ortho-v6-threejs-${tier}-${state}.glb`,output);
function disposeShown(model){
  if (!model.userData.loadedGlb) { release(model); return; }
  const textures=new Set();
  model.traverse(node=>{
    if(!node.isMesh)return;
    node.geometry.dispose();
    for(const slot of ['map','normalMap','roughnessMap','aoMap','metalnessMap','emissiveMap'])
      if(node.material[slot])textures.add(node.material[slot]);
    node.material.dispose();
  });
  for(const texture of textures)texture.dispose();
}
const hue = () => dye.checked && condition.value !== 'bare' ? color.value : '';
async function update() {
  const current = ++sequence, bare = condition.value === 'bare';
  const currentGraphic=item.value;
  byId('hd').href=new URL(`hd/${currentGraphic}.png`,output);
  const comparison = byId('comparison');
  for(const [key,filename] of [['views',`views/${currentGraphic}.png`],
                              ['bare',`bare/${currentGraphic}.png`]]) {
    const link=byId(key);
    const evidence=new URL(filename,output).href;
    if(link.href!==evidence)link.href=link.firstElementChild.src=evidence;
  }
  const locationURL=new URL(location.href);
  locationURL.searchParams.set('graphic',currentGraphic);
  history.replaceState(null,'',locationURL);
  const url = new URL(`comparisons/${item.value}.png`, output);
  if (comparison.href !== url.href) {
    comparison.href = url.href;
    comparison.firstElementChild.src = url.href;
  }
  download.disabled = true;
  try {
    const tint=hue();
    const model=bare||tint ? await build(currentGraphic,lod.value,bare?'new':condition.value,{bare,hue:tint}) :
      (await loader.loadAsync(modelFile(currentGraphic,lod.value,condition.value).href)).scene;
    if(!bare&&!tint)model.userData.loadedGlb=true;
    if (current !== sequence) return disposeShown(model);
    if (shown) {
      scene.remove(shown);
      disposeShown(shown);
    }
    scene.add(model);
    shown = model;
    if(framedGraphic !== item.value){ framedGraphic=item.value; reset(); }
    render();
    let triangles=0;
    model.traverse(child=>{if(child.isMesh)triangles+=(child.geometry.index?.count??child.geometry.attributes.position.count)/3;});
    status.textContent = `0x${currentGraphic} · ${triangles} 三角面 · ${lod.selectedOptions[0].text} · ${condition.selectedOptions[0].text}${tint?' · Hue '+tint:''}`;
    download.disabled = bare;
  } catch (error) {
    if (current === sequence) status.textContent = error.message;
  }
}
for (const control of [item, lod, condition, color, dye]) control.addEventListener('change', update);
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
  download.disabled = true;
  try {
    const url=shift ? URL.createObjectURL(new Blob([await exportModel(graphic,tier,state,shift)],{type:'model/gltf-binary'})) :
      modelFile(graphic,tier,state).href;
    const link = document.createElement('a');
    link.href = url;
    link.download = `${graphic}-ortho-v6-threejs-${tier}-${state}${shift ? '-' + shift.slice(1) : ''}.glb`;
    link.click();
    if(shift)setTimeout(() => URL.revokeObjectURL(url),750);
  } catch (error) {
    status.textContent = error.message;
  } finally {
    download.disabled = condition.value === 'bare';
  }
});
reset();
update();
