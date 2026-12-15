import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { modelCamera } from '../../house-3d/map-building.mjs';
import { build, output, release, spec } from './model.mjs';

export const comparison={standardFramePx:[56,140],standardAnchorPx:[28,113],
  directional:{color:'#fff3df',intensity:1.9,position:[-3,5,5]},hemisphere:{sky:'#eeeade',ground:'#705745',intensity:1.65}};
const references=fetch(new URL('references.json',output)).then(r=>{if(!r.ok)throw new Error('原图索引缺失。');return r.json();});
const png=canvas=>canvas.toDataURL('image/png').split(',')[1];
const loadImage=url=>new Promise((resolve,reject)=>{
  const image=new Image();
  image.onload=()=>resolve(image);image.onerror=reject;image.src=url.href;
});
function dispose(root){
  root.traverse(node=>{
    if(!node.isMesh)return;
    node.geometry.dispose();
    for(const texture of new Set(['map','normalMap','aoMap','roughnessMap','metalnessMap','emissiveMap'].map(key=>node.material[key]))){
      texture?.dispose();
      texture?.source.data?.close?.();
    }
    node.material.dispose();
  });
}

let renderContext;
function setup(){
  if(renderContext)return renderContext;
  const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
  const scene=new THREE.Scene();
  const {directional,hemisphere}=comparison;
  const light=new THREE.DirectionalLight(directional.color,directional.intensity);
  light.position.fromArray(directional.position);
  scene.add(light,new THREE.HemisphereLight(hemisphere.sky,hemisphere.ground,hemisphere.intensity));
  return renderContext={renderer,scene};
}

function board(w,h,title,subtitle){
  const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
  const ctx=canvas.getContext('2d');
  ctx.fillStyle='#222e2a';ctx.fillRect(0,0,w,h);
  ctx.fillStyle='#f3ead5';ctx.font='25px system-ui';ctx.fillText(title,20,36);
  ctx.font='14px system-ui';ctx.fillText(subtitle,20,61);
  return {canvas,ctx};
}

function fittedFrame(baseline, geometry) {
  const [anchorX,anchorY]=baseline.originalArt.worldAnchorPx;
  const [leftArt,topArt,rightArt,bottomArt]=baseline.originalArt.bboxPx??[0,0,...baseline.originalArt.sizePx];
  const x=[-15,15,leftArt-anchorX-8,rightArt-anchorX+8];
  const y=[-19,19,topArt-anchorY-8,bottomArt-anchorY+8];
  for(const bounds of [geometry?.high?.bounds,baseline.old?.boundsM && [baseline.old.boundsM.min,baseline.old.boundsM.max]]){
    if(!bounds)continue;
    const [lo,hi]=bounds;
    const tile=22/1.16,z=4/.126;
    x.push((lo[0]-hi[2])*tile-5,(hi[0]-lo[2])*tile+5);
    y.push((lo[0]+lo[2])*tile-hi[1]*z-5,(hi[0]+hi[2])*tile-lo[1]*z+5);
  }
  const left=Math.floor(Math.min(...x)),right=Math.ceil(Math.max(...x));
  const top=Math.floor(Math.min(...y)),bottom=Math.ceil(Math.max(...y));
  return [right-left,bottom-top,-left,-top];
}

export function inspect(model){
  model.updateMatrixWorld(true);
  const box=new THREE.Box3().setFromObject(model);
  const bounds=[box.min,box.max].map(v=>v.toArray().map(n=>Number(n.toFixed(6))));
  let triangles=0;
  const roles=[];
  model.traverse(node=>{
    if(!node.isMesh)return;
    const position=node.geometry.attributes.position;
    if(!position||position.count%3)throw new Error('无效三角面。');
    for(const component of position.array)if(!Number.isFinite(component))throw new Error('几何超出有限空间。');
    triangles+=position.count/3;
    roles.push(node.name);
  });
  return{bounds,triangles,roles};
}

export async function structural(graphic){
  const item=(await spec).items[graphic], geometry={};
  for(const lod of ['high','low']){
    const model=await build(graphic,lod,'new',{bare:true});
    const g=inspect(model);
    if(!g.triangles||g.bounds.flat().some(n=>!Number.isFinite(n)))throw new Error(`无效零件 ${graphic}`);
    geometry[lod]=g;
    release(model);
  }
  const diff=geometry.high.bounds.flat().map((n,i)=>Math.abs(n-geometry.low.bounds.flat()[i]));
  if(Math.max(...diff)>.0201)throw new Error(`0x${graphic} LOD 外边界偏差 ${Math.max(...diff)} m`);
  return {...geometry,lodEdgeDeviationM:Math.max(...diff)};
}

function score(pixels, references, width, height) {
  const overlap=references.map(()=>0), unions=references.map(()=>0);
  let left=width,right=-1,top=height,bottom=-1,count=0;
  for(let y=0;y<height;y++)for(let x=0;x<width;x++){
    const opaque=pixels[4*((height-1-y)*width+x)+3]>48;
    for(const [index,mask] of references.entries()){
      const visible=mask[4*(y*width+x)+3]>48;
      overlap[index]+=opaque&&visible;
      unions[index]+=opaque||visible;
    }
    if(!opaque)continue;
    left=Math.min(left,x);right=Math.max(right,x);
    top=Math.min(top,y);bottom=Math.max(bottom,y);
    count++;
  }
  return {iou:overlap.map((n,i)=>unions[i]?Number((n/unions[i]).toFixed(5)):1),
    count,pixelBounds:count?[left,top,right+1,bottom+1]:null,
    borderContact:count>0&&(left===0||right===width-1||top===0||bottom===height-1)};
}

export async function compare(graphic,{bare=false,audit=false}={}){
  const item=(await spec).items[graphic];
  const baseline=(await references)[graphic];
  const [source,hd,structure]=await Promise.all([
    loadImage(new URL(baseline.referencePng.file,output)),
    loadImage(new URL(baseline.hdReference.file,output)),
    fetch(new URL(`structural/${graphic}.json`,output)).then(response=>{
      if(!response.ok)throw new Error('结构记录缺失');
      return response.json();
    })
  ]);
  const {renderer,scene}=setup();
  const loader=new GLTFLoader();
  const [w,h,ax,ay]=fittedFrame(baseline,structure);
  const scale=Math.min(5.2,261/w,360/h);
  const W=Math.round(w*scale),H=Math.round(h*scale);
  renderer.setSize(W,H);
  const camera=modelCamera(w,h,w/2-ax,h/2-ay);
  const [footX,footY]=baseline.originalArt.worldAnchorPx;
  const x0=(ax-footX)*W/w,y0=(ay-footY)*H/h;
  const width=source.width*W/w,height=source.height*H/h;
  const sprites=[source,hd].map((image,i)=>{
    const c=document.createElement('canvas');c.width=W;c.height=H;
    const ctx=c.getContext('2d',{willReadFrequently:true});
    ctx.imageSmoothingEnabled=i!==0;
    ctx.drawImage(image,x0,y0,width,height);
    return {canvas:c,mask:ctx.getImageData(0,0,W,H).data};
  });
  const masks=sprites.map(image=>image.mask);
  const states=bare?['new']:['aged','new'];
  const step=H+60,column=Math.max(172,W+18);
  const {canvas,ctx}=board(column*4+24,81+states.length*step,
    `0x${graphic} ${item.name} · ${bare?'素模回投':'同视角对照'}`,
    `TileData ${item.heightZ} Z · 图像共用挂点 · 模型共用 UO 正交投影和灯位`);
  const pixels=new Uint8Array(W*H*4);
  const gl=renderer.getContext();
  const evidence=[];
  for(const [row,state] of states.entries()){
    const title=state==='aged'?'陈旧':'崭新';
    const labels=['UO 原图','高清图 · 4×',bare?'V5 · 素模':`V5 · ${title}`,bare?'V6 · 素模':`V6 · ${title}`];
    const y=79+row*step;
    const models=await Promise.all([
      loader.loadAsync(new URL(bare?`../1f1c-1f4d-orthographic-v5/geometry/${graphic}-high.glb`:
        `../${baseline.oldByCondition[state].path}`,output).href).then(x=>x.scene),
      bare?build(graphic,'high','new',{bare:true}):
        loader.loadAsync(new URL(`models/${graphic}-ortho-v6-threejs-high-${state}.glb`,output).href).then(x=>x.scene)
    ]);
    if(bare){
      models[0].traverse(node=>{
        if(!node.isMesh)return;
        node.material.dispose();
        node.material=new THREE.MeshStandardMaterial({color:'#b3a28f',roughness:.85});
      });
    }
    const results=[];
    for(const [col,label] of labels.entries()){
      const x=14+col*column;
      ctx.fillStyle='#192420';ctx.fillRect(x,y,column-5,H+45);
      ctx.fillStyle='#f3ead5';ctx.font='16px system-ui';ctx.fillText(label,x+9,y+23);
      const left=x+Math.floor((column-5-W)/2);
      if(col<2){
        ctx.drawImage(sprites[col].canvas,left,y+33);
        continue;
      }
      const model=models[col-2];
      scene.add(model);
      renderer.render(scene,camera);
      ctx.drawImage(renderer.domElement,left,y+33);
      gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
      results.push(score(pixels,masks,W,H));
      scene.remove(model);
      if(bare&&col===3)release(model);else dispose(model);
    }
    evidence.push({state,v5:results[0],v6:results[1]});
  }
  return audit?{png:png(canvas),evidence,frame:{width:w,height:h,anchor:[ax,ay],output:[W,H]}}:png(canvas);
}

export async function fourViews(ids){
  const design=await spec,{renderer,scene}=setup();
  renderer.setSize(130,143);
  const {canvas,ctx}=board(290,474,'素模四视图','正、侧、顶、底采用同一比例。');
  for(const [i,id] of ids.entries()){
    const x=10+(i%5)*280,y=80+Math.floor(i/5)*370;
    ctx.fillStyle='#192420';ctx.fillRect(x,y,269,360);
    ctx.fillStyle='#f3ead5';ctx.font='16px system-ui';ctx.fillText(`0x${id} · ${design.items[id].name}`,x+9,y+23);
    const model=await build(id,'high','new',{bare:true,canonical:design.items[id].form==='skull'});
    const {bounds}=inspect(model);
    const center=new THREE.Vector3(...bounds[0]).lerp(new THREE.Vector3(...bounds[1]),.5);
    const poses=[[0,0,8],[8,0,0],[0,8,0],[0,-8,0]];
    const span=Math.max(.48,...bounds[1].map((n,i)=>(n-bounds[0][i])*.62));
    for(const [index,pose] of poses.entries()){
      const loc=[x+6+index%2*134,y+28+Math.floor(index/2)*159];
      const camera=new THREE.OrthographicCamera(-span*130/143,span*130/143,span,-span,.01,25);
      camera.position.copy(center).add(new THREE.Vector3(...pose));
      if(index>1)camera.up.set(0,0,index===2?-1:1);
      camera.lookAt(center);scene.add(model);renderer.render(scene,camera);scene.remove(model);
      ctx.drawImage(renderer.domElement,...loc);ctx.font='13px system-ui';ctx.fillStyle='#c4cdc2';
      ctx.fillText(['正视','侧视','顶视','底视'][index],loc[0]+8,loc[1]+153);
    }
    const rulerMeters=span<.55?.2:span<1.7?.5:1;
    const ruler=rulerMeters*143/(2*span);
    ctx.fillStyle='#c4cdc2';ctx.fillRect(x+14,451,ruler,2);
    ctx.fillText(rulerMeters+' m',x+20+ruler,457);
    release(model);
  }
  return png(canvas);
}
