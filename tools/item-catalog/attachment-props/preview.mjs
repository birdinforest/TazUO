import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { exportGlb, file, items, output, recolor } from './model.mjs';

const byId=id=>document.getElementById(id);
const [item,lod,state,color,dye,stage,status,download]=['item','lod','state','color','dye','stage','status','download'].map(byId);
for(const [id,entry] of Object.entries(items))item.add(new Option(entry.name,id));
const requested=new URL(location.href).searchParams.get('item');
item.value=Object.hasOwn(items,requested)?requested:'ref-01';
const renderer=new T.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
stage.append(renderer.domElement);
const scene=new T.Scene();
scene.background=new T.Color('#252a23');
const key=new T.DirectionalLight('#fff3df',2.3);
key.position.set(-2,4,5);
scene.add(key,new T.HemisphereLight('#edf0ff','#92795f',1.8));
const camera=new T.PerspectiveCamera(35,1,.008,50);
const orbit=new OrbitControls(camera,renderer.domElement);
const loader=new GLTFLoader();
const paint=()=>renderer.render(scene,camera);
orbit.addEventListener('change',paint);
let current,sequence=0;

function release(model) {
  if(!model)return;
  const textures=new Set();
  model.traverse(mesh=>{
    if(!mesh.isMesh)return;
    mesh.geometry.dispose();
    for(const key of ['map','normalMap','occlusionMap','aoMap','metalnessMap','roughnessMap'])
      if(mesh.material[key])textures.add(mesh.material[key]);
    mesh.material.dispose();
  });
  for(const texture of textures)texture.dispose();
}
function frame(id,model) {
  const b=new T.Box3().setFromObject(model);
  const size=b.getSize(new T.Vector3());
  const center=b.getCenter(new T.Vector3());
  const direction=new T.Vector3(...items[id].camera).normalize();
  orbit.target.copy(center);
  camera.position.copy(center).addScaledVector(direction,Math.max(size.x,size.y,size.z)*1.8);
  orbit.update();
}
new ResizeObserver(()=>{
  renderer.setSize(stage.clientWidth,stage.clientHeight);
  camera.aspect=stage.clientWidth/stage.clientHeight;
  camera.updateProjectionMatrix();
  paint();
}).observe(stage);

async function update() {
  const token=++sequence;
  const id=item.value,tier=lod.value,condition=state.value,swatch=dye.checked?color.value:'';
  for(const [element,folder] of [['comparison','comparisons'],['bare','bare'],['views','views'],['reference','references']]){
    const link=byId(element);
    link.href=new URL(`${folder}/${id}.png`,output);
    if(link.firstElementChild)link.firstElementChild.src=link.href;
  }
  const url=new URL(location.href);
  url.searchParams.set('item',id);
  history.replaceState(null,'',url);
  download.disabled=true;
  status.textContent='载入模型…';
  try{
    const {scene:model}=await loader.loadAsync(file(id,tier,condition).href);
    if(token!==sequence){release(model);return;}
    if(swatch)recolor(model,swatch);
    const refocus=current?.id!==id;
    if(current){scene.remove(current.model);release(current.model);}
    current={id,tier,condition,swatch,model};
    scene.add(model);
    if(refocus)frame(id,model);
    paint();
    status.textContent=`${items[id].name} · ${tier==='high'?'高模':'低模'} · ${condition==='aged'?'陈旧':'崭新'}${swatch?' · Hue '+swatch:''}`;
    download.disabled=false;
  }catch(error){
    if(token===sequence)status.textContent=error.message;
  }
}
for(const input of [item,lod,state,color,dye])input.addEventListener('change',update);
download.addEventListener('click',async()=>{
  const {id,tier,condition,swatch,model}=current;
  const anchor=document.createElement('a');
  download.disabled=true;
  try{
    const href=swatch?URL.createObjectURL(new Blob([await exportGlb(model)],{type:'model/gltf-binary'})):
      file(id,tier,condition).href;
    anchor.href=href;
    anchor.download=`${id}-${tier}-${condition}${swatch?'-'+swatch.slice(1):''}.glb`;
    anchor.click();
    if(swatch)setTimeout(()=>URL.revokeObjectURL(href),1000);
  }catch(error){status.textContent=error.message;}
  finally{download.disabled=false;}
});
update();
