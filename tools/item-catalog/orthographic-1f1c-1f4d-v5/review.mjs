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

function fittedFrame(baseline, geometry, width, height) {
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

export async function compare(graphic,{bare=false,fit=false,audit=false}={}){
  const item=(await spec).items[graphic];
  const source=await loadImage(new URL(`source/${graphic}.png`,output));
  const {renderer,scene}=setup();const loader=new GLTFLoader();
  const baseline=(await references)[graphic];
  const wide=item.form==='caveEntrance';
  let w=Math.max(56,source.width+8),h=Math.max(140,source.height+10),ax=w/2,ay=wide?h-27:Math.max(113,h-27);
  if(fit&&!wide){
    const response=await fetch(new URL(`structural/${graphic}.json`,output));
    if(response.ok)[w,h,ax,ay]=fittedFrame(baseline,await response.json(),w,h);
  }
  const scale=Math.min(3.48,285/w,398/h);
  const W=Math.round(w*scale),H=Math.round(h*scale);
  renderer.setSize(W,H);
  const camera=wide?new THREE.OrthographicCamera(-w/52,w/52,ay/32,-(h-ay)/32,.1,35):modelCamera(w,h,w/2-ax,h/2-ay);
  if(wide){camera.position.set(.62,.34,16);camera.lookAt(0,0,0);}
  const maskCanvas=document.createElement('canvas');maskCanvas.width=W;maskCanvas.height=H;
  const maskCtx=maskCanvas.getContext('2d',{willReadFrequently:true});
  const sourceLeft=Math.round((ax-Math.floor(source.width/2))*W/w);
  const sourceTop=Math.round((ay-source.height+22)*H/h);
  const sourceW=Math.round(source.width*W/w),sourceH=Math.round(source.height*H/h);
  maskCtx.imageSmoothingEnabled=false;
  maskCtx.drawImage(source,sourceLeft,sourceTop,sourceW,sourceH);
  const mask=maskCtx.getImageData(0,0,W,H).data;
  const oldScores=new Map();
  const evidence=[];
  const states=bare?['aged']:['aged','new'];
  const step=H+64, columns=W+23;
  const {canvas,ctx}=board(columns*3+27,78+states.length*step,`0x${graphic} ${item.name} · ${bare?'素模回投':'同视角对照'}`,
    item.blank ? '该 Graphic 的原图全透明。素模回投显示调试挂点，成品保留透明。':
      `TileData ${item.heightZ} Z。原图保留精灵明暗；3D 共用挂点、投影、缩放和灯位。`);
  for(const [r,state] of states.entries()){
    const y=78+r*step;
    for(const col of [0,1,2]){
      const x=15+col*columns;
      ctx.fillStyle='#192420';ctx.fillRect(x,y,W+13,H+51);
      const condition=state==='aged'?'陈旧':'崭新';
      ctx.fillStyle='#f3ead5';ctx.font='18px system-ui';
      ctx.fillText(col===0?'UO 原图':col===1?(baseline.old?`V4 · ${condition}`:'无旧模型'):(bare?'新版素模':`新版 · ${condition}`),x+9,y+25);
      if(!col){
        if(r>0){
          ctx.putImageData(ctx.getImageData(x+6,112,W,H),x+6,y+34);
          continue;
        }
        ctx.imageSmoothingEnabled=false;
        ctx.drawImage(source,x+6+sourceLeft,y+34+sourceTop,sourceW,sourceH);
        ctx.imageSmoothingEnabled=true;
        continue;
      }
      if(col===1&&!baseline.old){
        ctx.font='14px system-ui';ctx.fillStyle='#a8b5ad';ctx.fillText('本地模型目录无旧候选',x+9,y+64);
        continue;
      }
      const bareModel=bare&&col===2;
      const path=col===1?`../${(baseline.oldByCondition?.[state]??baseline.old).path}`:
        `models/${graphic}-ortho-v5-threejs-high-${state}.glb`;
      const model=bareModel?await build(graphic,'high','new',{bare:true}):(await loader.loadAsync(new URL(path,output).href)).scene;
      scene.add(model);renderer.render(scene,camera);ctx.drawImage(renderer.domElement,x+6,y+34);scene.remove(model);
      if(col>0){
        const gl=renderer.getContext(), pixels=new Uint8Array(W*H*4);
        gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
        let left=W,right=-1,bottom=H,top=-1,count=0,intersection=0,union=0;
        for(let v=0;v<H;v++)for(let u=0;u<W;u++){
          const modelPixel=pixels[4*(v*W+u)+3]>48;
          const sourcePixel=mask[4*((H-1-v)*W+u)+3]>48;
          if(modelPixel||sourcePixel)union++;
          if(modelPixel&&sourcePixel)intersection++;
          if(!modelPixel)continue;
          count++;left=Math.min(left,u);right=Math.max(right,u);bottom=Math.min(bottom,v);top=Math.max(top,v);
        }
        const iou=union?Number((intersection/union).toFixed(5)):1;
        if(col===1){oldScores.set(state,iou);dispose(model);continue;}
        const pixelBounds=count?[left,H-1-top,right+1,H-bottom]:null;
        const relativeBounds=pixelBounds?.map((value,i)=>i%2?value*h/H-ay:value*w/W-ax);
        const reference=(item.fitSpriteBox??baseline.originalArt.bboxPx)?.map((value,i)=>value-baseline.originalArt.worldAnchorPx[i%2]);
        evidence.push({state,maskIoU:iou,v4MaskIoU:oldScores.get(state)??null,pixelBounds,count,borderContact:count>0&&(left===0||bottom===0||right===W-1||top===H-1),
          edgeResidualPx:reference&&relativeBounds?.map((value,i)=>Number((value-reference[i]).toFixed(2)))});
      }
      if(bareModel)release(model);else dispose(model);
    }
  }
  return audit?{png:png(canvas),evidence,frame:{width:w,height:h,anchor:[ax,ay],output:[W,H]}}:png(canvas);
}

export async function fourViews(ids){
  const design=await spec,{renderer,scene}=setup();
  renderer.setSize(130,143);
  const {canvas,ctx}=board(290,456,'素模四视图','正、侧、顶、底采用同一比例。');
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
    release(model);
  }
  return png(canvas);
}
