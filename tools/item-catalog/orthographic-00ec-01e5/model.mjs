import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { addBlock, addPolygon, polygonStrip, joinPier, buildCorner, archSegment, windowBay,
  ordinaryBay, append, towerPart, shapedPanel, shapedColumn, roundTimber } from '../orthographic-0056-00eb/model.mjs';

export { rig, moldedBay, solidArch, pillar, masonryStructure, smoothStructure };

export const output = new URL('../../../art/item/00ec-01e5-orthographic-v2/', import.meta.url);
export const spec = fetch(new URL('design.json',import.meta.url)).then(r=>{
  if(!r.ok)throw new Error('无法读取构件设计。');return r.json();
});
const loader=new THREE.TextureLoader(), cache=new Map();
const labels={stone:'Rubble masonry', face:'Wall surface', dressing:'Dressed edge', frieze:'Carved sandstone',
  oak:'Stained timber', wood:'Structural timber', cut:'End grain', reed:'Rattan strips', skin:'Stretched hide',
  lashing:'Rope and fasteners', glassBlue:'Pale blue glass', glassDark:'Dark glazing', mortar:'Recessed joints'};
const color={stone:'#aaa496',face:'#c5b9a0',dressing:'#c4b9a0',frieze:'#9d885f',oak:'#805f49',wood:'#a28a63',
  cut:'#c1a685',reed:'#aba078',skin:'#a99673',lashing:'#a89867',mortar:'#585147'};
function maps(lod,condition,atlas){
  const stem=`textures/${lod}/${atlas}-${condition}`;
  if(!cache.has(stem)){
    cache.set(stem,Promise.all(['albedo','normal','orm'].map(channel=>loader.loadAsync(new URL(`${stem}-${channel}.png`,output).href)))
      .then(([map,normalMap,orm])=>{
        map.colorSpace=THREE.SRGBColorSpace;
        for(const texture of [map,normalMap,orm])texture.anisotropy=8;
        return {map,normalMap,aoMap:orm,roughnessMap:orm,metalnessMap:orm};
      }).catch(error=>{cache.delete(stem);throw error;}));
  }
  return cache.get(stem);
}

async function finish(item,role,lod,condition,bare,geometryOnly){
  if(role==='mortar'||role==='lashing')
    return new THREE.MeshStandardMaterial({name:labels[role],color:color[role],roughness:.91});
  if(role.startsWith('glass')){
    return new THREE.MeshStandardMaterial({name:labels[role],color:role==='glassBlue'?'#8ebdc3':'#465b5a',
      opacity:bare?.40:.59,transparent:true,roughness:.28,metalness:.11,depthWrite:false,side:THREE.DoubleSide});
  }
  const woody=['wood','oak','cut','reed','skin'].includes(role);
  const atlas={
    stone:item.family,face:item.family,dressing:item.family==='sand'?'sand':'trim',frieze:'frieze',oak:'oak',
    wood:item.family==='log'?'log':item.family==='plaster'?'oak':'bamboo',cut:'cut',reed:'rattan',skin:'hide',
  }[role];
  const textures=bare||geometryOnly?null:await maps(lod,condition,atlas);
  const tint=['stone','face','reed','skin','wood'].includes(role)?item.tone:'#ffffff';
  const relief=condition==='aged'?.72:.49;
  return new THREE.MeshStandardMaterial({name:labels[role],color:bare?color[role]:tint,
    ...textures,roughness:bare?.87:1,metalness:bare?0:1,
    normalScale:new THREE.Vector2(relief,relief),aoMapIntensity:.90,
    userData:{atlas,uvGroup:woody?'wood':'mineral',hueChannel:'baseColor',condition,normalStrength:relief}});
}

const V=(x,y,z)=>new THREE.Vector3(x,y,z);
const P=(x,y)=>new THREE.Vector2(x,y);
const range=(a,b,t)=>THREE.MathUtils.lerp(a,b,t);
function rect(l,r,b,t){return [P(l,b),P(r,b),P(r,t),P(l,t)];}

function rig(parts,axis,half,high,seed) {
  function block(l,r,b,t,d,role,z=0,round=false) {
    if(r-l<.004||t-b<.004)return;
    addBlock(parts,[r-l,t-b,d],V((l+r)/2,(b+t)/2,z),role,axis,half,high,Math.abs(seed),round);
  }
  function sheet(points,holes,d,role,offset=0){
    const stack=parts[role].position, start=stack.length;
    addPolygon(parts,points,holes,d,role,axis,half,Math.abs(seed),high);
    if(offset)for(let i=start;i<stack.length;i+=3)stack[i+(axis==='z'?0:2)]+=axis==='z'?-offset:offset;
  }
  function beam(start,end,width,depth,role,round=false) {
    const a=V(...start),b=V(...end),delta=b.clone().sub(a),len=delta.length();
    if(len<.005)return;
    const mesh=round?new THREE.CylinderGeometry(width*.48,width*.5,len,high?9:6,1,false).toNonIndexed():
      high?new RoundedBoxGeometry(width,len,depth,1,.009):new THREE.BoxGeometry(width,len,depth).toNonIndexed();
    mesh.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0,1,0),delta.normalize()));
    mesh.translate(...a.lerp(b,.5));
    const pos=axis==='z'?p=>p.set(half-p.z,p.y,p.x):p=>{p.z+=half;};
    const normal=axis==='z'?n=>n.set(-n.z,n.y,n.x):null;
    if(round){
      for(const group of mesh.groups)append(parts,mesh,group.materialIndex?'cut':role,pos,normal,group.start,group.start+group.count);
    }else append(parts,mesh,role,pos,normal);
    mesh.dispose();
  }
  return {block,sheet,beam};
}

function opening(item){
  if(item.form==='window'){
    const w=item.opening/2;
    const radius=y=>y<=item.spring?w:w*Math.sqrt(Math.max(0,1-((y-item.spring)/(item.crown-item.spring))**2));
    return polygonStrip(item.sill,item.crown-.0006,y=>-radius(y),y=>radius(y),22);
  }
  return rect(-item.opening/2,item.opening/2,item.sill,item.crown);
}

function moldedBay(parts,item,axis,half,high,seed){
  const {block,sheet,beam}=rig(parts,axis,half,high,seed);
  const d=item.depth,h=item.height;
  const plaster=item.family==='plaster', trim=plaster?'oak':'dressing';
  const l=-half,r=item.form==='corner'?half-d*.52:half;
  const hasHole=item.form==='window'||item.form==='glazed';
  const hole=hasHole?opening(item):null;
  const molded=plaster?!item.low:item.mold>0;
  const cap=plaster?Math.min(.167,h*.19):item.mold===3?Math.min(.209,h*.30):Math.min(.076,h*.22);
  sheet(rect(l,r,0,h),hole?[hole]:[],d,'face');
  if(molded){
    const widths=plaster?[.034,.052,.039]:item.mold===3?[.034,.047,.066,.038]:[.038,.031];
    let f=0;
    for(const [j,c] of widths.entries()){
      const cH=Math.min(c,cap/widths.length*1.33);
      const there=d+[.091,.066,.049,.033][j];
      block(l,r,h-f-cH,h-f,there,trim);
      block(l,r,f,f+cH,there,trim);
      f+=cH;
    }
  }
  if(item.post){
    const u=item.post<0?l:r;
    block(u-.066,u+.066,.013,h-.015,d+.072,'oak');
  }
  if(item.brace||item.lattice){
    for(const z of [-1,1]){
      const vz=z*(d/2+.007), lean=(item.brace??(axis==='x'?1:-1));
      if(item.brace)beam([lean>0?l+.08:r-.07,.15,vz],[lean>0?r-.09:l+.08,h-.145,vz],.079,.048,'oak');
      if(item.lattice){
        const upperBottom=h*.68;
        beam([l+.018,upperBottom,vz],[r-.018,upperBottom,vz],.064,.043,'oak');
        for(const [a,b] of [[l+.027,-.01],[-.01,r-.027]]){
          beam([a,h-.175,vz],[b,upperBottom,vz],.047,.045,'oak');
          beam([a,upperBottom,vz],[(a+b)*.5,h-.178,vz],.045,.044,'oak');
        }
        if(item.lattice===2&&!hasHole){
          beam([l+.05,.18,vz],[r-.055,upperBottom,vz],.074,.049,'oak');
          beam([l+.045,.70,vz],[r-.043,.70,vz],.065,.047,'oak');
          beam([l+.07,h*.47,vz],[-.014,.18,vz],.053,.045,'oak');
        }
      }
    }
  }
  if(!hasHole)return;
  if(plaster){
    const w=item.opening/2,b=item.sill,t=item.crown;
    for(const x of [-w,w])block(x-.041,x+.041,b-.025,t+.032,d+.092,'oak');
    for(const y of [b,t])block(-w-.061,w+.061,y-.04,y+.04,d+.098,'oak');
    sheet(hole,[],.014,item.glass==='blue'?'glassBlue':'glassDark');
    const columns=item.columns??item.grid??2,rows=item.grid??2;
    for(let n=1;n<columns;n++){
      const x=range(-w,w,n/columns);
      block(x-.012,x+.012,b,t,.056,'oak');
    }
    for(let n=1;n<rows;n++){
      const y=range(b,t,n/rows);
      block(-w,w,y-.013,y+.013,.061,'oak');
    }
  }else{
    const a=item.opening/2, rise=item.crown-item.spring, segments=high?15:9;
    for(let i=0;i<segments;i++){
      const u=Math.PI*i/segments,v=Math.PI*(i+1)/segments;
      const p=(t,pad)=>P((a+pad)*Math.cos(t),item.spring+(rise+pad)*Math.sin(t));
      sheet([p(u,0),p(v,0),p(v,.057),p(u,.057)],[],d+.039,'dressing');
    }
    for(const x of [-a,a])block(x+(x<0?-.055:0),x+(x>0?.055:0),item.sill,item.spring,d+.039,'dressing');
    block(-a-.07,a+.07,item.sill-.058,item.sill,d+.079,'dressing');
  }
}

function solidArch(parts,item,axis,half,high,seed){
  const {block,sheet}=rig(parts,axis,half,high,seed);
  const h=item.height,d=item.depth;
  const suspended=item.form==='archHead'||item.form==='archHanging';
  const floor=item.minY??0;
  const bend=suspended?floor:item.spring;
  const reach=y=>1-Math.sqrt(Math.max(0,1-THREE.MathUtils.clamp((y-bend)/(h-bend),0,1)**2));
  const clear=item.foot??.25;
  const start=-half,end=item.form==='archCorner'?half-d*.5:half;
  const span=y=>clear+(end-start-clear)*reach(y);
  const shape=polygonStrip(floor,h,suspended?()=>start:y=>end-span(y),
    suspended?y=>start+span(y):()=>end,high?25:13);
  sheet(shape,[],d,'face');
  if(item.family==='plaster'){
    for(const [i,c] of [.05,.045,.037].entries()){
      const t=h-i*.041;
      block(start,end,t-c,t,d+(.073-i*.012),'oak');
    }
    if(!suspended)block(end-clear,end,0,.113,d+.072,'oak');
    if(item.post)block(end-.093,end,0,h-.13,d+.046,'oak');
  }
  if(item.frieze){
    const lo=h*.55,hi=h*.73;
    const left=suspended?()=>start:y=>end-span(y),right=suspended?y=>start+span(y):()=>end;
    sheet(polygonStrip(lo,hi,left,right,high?10:6),[],d+.026,'frieze');
  }
}

function pillar(parts,item,half,high,seed) {
  const h=item.height,d=item.depth;
  const anchor=half;
  const hB=h*.118,hT=h*.112,width=item.family==='sand'?.55:.56;
  const cap=(y,size,draw)=>addBlock(parts,[size,draw,size],V(anchor,y,anchor),'dressing',null,half,high,seed,true);
  cap(hB*.40,width,hB*.8);
  cap(hB*.88,width*.89,hB*.24);
  cap(h-hT*.40,width,hT*.8);
  cap(h-hT*.82,width*.87,hT*.23);
  const shaft=new THREE.LatheGeometry([
    P(width*.41,hB*.93),P(width*.37,hB*1.19),P(width*.326,hB*1.42),
    P(width*.284,h*.37),P(width*.276,h*.67),P(width*.326,h-hT*1.65),
    P(width*.36,h-hT*1.33),P(width*.41,h-hT*.90),
  ],high?24:12).toNonIndexed();
  shaft.translate(anchor,0,anchor);
  append(parts,shaft,'face');shaft.dispose();
  if(item.mold>1)for(const dep of [.144,.855]){
    const band=new THREE.CylinderGeometry(width*.39,width*.40,h*.025,high?22:10,1,false).toNonIndexed();
    band.translate(anchor,h*dep,anchor);append(parts,band,'dressing');band.dispose();
  }
}

function rodStructure(parts,item,half,high,seed){
  const upright=(item.form==='pier'||item.form==='support');
  if(upright)roundTimber(parts,item.depth,item.height,[half,item.height/2,half],null,half,high);
  for(const axis of item.axes){
    const {beam}=rig(parts,axis,half,high,seed);
    const h=item.height;
    beam([-half,h-.076,0],[half-.016,h-.075,0],item.depth,.11,'wood',true);
    if(item.form==='support'||item.brace){
      const near=item.form==='support'?half-.026:.24;
      const base=item.form==='support'?h*.48:item.minY+.07;
      beam([near,base,0],[-half+.18,h-.112,0],item.depth*.62,.072,'wood',true);
    }
  }
}

function weave(parts,item,axis,half,high,seed){
  const {beam,sheet}=rig(parts,axis,half,high,seed);
  const h=item.height,d=item.depth;
  const corner=item.form==='corner';
  const l=-half+(item.post===-1?.067:0),r=half-(corner||item.post>0?.067:0);
  const isHide=item.family==='hide';
  const hanging=item.form==='shutter', window=item.form==='rectWindow';
  const a=-(item.opening??0)/2,b=-a,sill=item.sill??h*.43,top=item.crown??h*.75;
  const section=(x0,x1,y0,y1)=>{
    if(x1-x0<.009||y1-y0<.009)return;
    if(isHide){
      const fringe=[P(x0,y0+.012),P(range(x0,x1,.30),y0),P(range(x0,x1,.72),y0+.014),P(x1,y0+.025),P(x1,y1),P(x0,y1-.013)];
      sheet(fringe,[],.045,'skin');
    }else{
      sheet(rect(x0,x1,y0,y1),[],.038,'reed');
      if(high){
        const N=Math.max(2,Math.round((x1-x0)*18)),M=Math.max(2,Math.round((y1-y0)*11));
        for(let i=0;i<N;i++){
          const x=range(x0,x1,(i+.5)/N);
          beam([x,y0,.022+(i%2)*.008],[x,y1,.022+(i%2)*.008],.022,.016,'reed');
        }
        for(let i=0;i<M;i++){
          const y=range(y0,y1,(i+.5)/M);
          beam([x0,y,-.009+(i%2)*.013],[x1,y,-.009+(i%2)*.013],.025,.011,'reed');
        }
      }
    }
  };
  if(window){
    section(l,r,.095,sill);section(l,r,top,h-.09);section(l,a,sill,top);section(b,r,sill,top);
    if(item.straps===1) beam([a,top+.02,.024],[b,top+.02,.024],.065,.016,'lashing');
  }else if(hanging){
    section(l,r,.08,h*.47);
    if(item.awning===1){
      const hatch=new THREE.BoxGeometry(r-l,.032,.62).toNonIndexed();
      hatch.rotateX(Math.PI*.20).translate((l+r)/2,h*.78,.28);
      append(parts,hatch,'reed',p=>{if(axis==='z')p.set(half-p.z,p.y,p.x);else p.z+=half;},
        n=>{if(axis==='z')n.set(-n.z,n.y,n.x);});hatch.dispose();
    }
    for(const u of [l,r])beam([u,h*.44,0],[u,h*.90,.31],.033,.027,'wood',true);
  }else section(l,r,.101,h-.091);
  if(!isHide){
    for(const y of [.08,h-.075])beam([l,y,0],[r,y,0],.077,.08,'wood',true);
    if(!corner)for(const u of [l,r])beam([u,.079,0],[u,h-.062,0],.057,.065,'wood',true);
  }
  const ties=item.straps===2?[.11,h-.13]:[h-.12];
  if(isHide)for(const y of ties)for(let i=0;i<6;i++){
    const x=range(l,r,(i+.5)/6);
    beam([x-.028,y-.034,.029],[x+.028,y+.035,.030],.035,.036,'lashing');
  }
  if(item.post&&!corner){
    const u=item.post<0?-half:half;
    beam([u,.012,0],[u,h-.013,0],.151,.151,'wood',true);
  }
}

function masonryStructure(parts,item,half,high,seed){
  const d=item.depth,h=item.height;
  if(item.form==='corner')buildCorner(parts,item,half,high,seed);
  else if(item.form==='pier')joinPier(parts,item,half,high,seed,false);
  else if(item.form==='column'){
    if(item.family==='sand')pillar(parts,item,half,high,seed);
    else shapedColumn(parts,{...item,foot:d*1.05,taper:.66},half,high,seed);
  }else if(item.form==='cap'){
    const y=item.minY??0,w=d;
    const shape=[P(-w*.58,y),P(w*.47,y),P(w*.54,h*.68),P(w*.21,h),P(-w*.41,h)];
    addPolygon(parts,shape,[],d,'stone','x',half,seed,high);
  }else if(item.form==='fortCorner'){
    const gap=.21;
    for(const axis of item.axes){
      const {block}=rig(parts,axis,half,high,seed);
      for(let r=0;r<item.courses;r++){
        const y0=h*r/item.courses+.006,y1=h*(r+1)/item.courses-.005;
        block(-half,half-gap,y0,y1,d*.52,'stone');
      }
    }
    joinPier(parts,{...item,depth:d*.51},half,high,seed,true);
  }else if(item.form.startsWith('fort'))towerPart(parts,item,half,high,seed);
  else if(item.form==='pyramid'){
    shapedColumn(parts,{...item,foot:d*1.16,depth:d*.14,taper:1.02,courses:8},half,high,seed);
  }else if(item.form==='slope'||item.form==='wedge'){
    shapedPanel(parts,item,half,high,seed);
  }else{
    if(item.form==='archCorner')joinPier(parts,item,half,high,seed,false);
    for(const axis of item.axes){
      if(item.form==='archCut'||item.form==='archHanging')solidArch(parts,item,axis,half,high,seed);
      else if(item.form.startsWith('arch'))archSegment(parts,item,axis,half,high,seed);
      else if(item.form==='window')windowBay(parts,item,axis,half,high,seed);
      else ordinaryBay(parts,item,axis,half,high,seed);
    }
  }
  if(item.frieze&&(!item.form.startsWith('arch')||item.form==='archCorner')){
    const center=h*.70, band=Math.min(.364,h*.28);
    for(const axis of item.axes){
      const {block}=rig(parts,axis,half,high,seed);
      block(-half,half-(item.form==='corner'?d*.45:0),center-band*.5,center+band*.5,d+.033,'frieze');
    }
    if(item.form==='pier'||item.form==='corner')
      addBlock(parts,[d+.034,band,d+.034],V(half,center,half),'frieze',null,half,high,seed);
  }
}

function smoothStructure(parts,item,half,high,seed){
  const d=item.depth,h=item.height;
  if(item.form==='column'){pillar(parts,item,half,high,seed);return;}
  const plaster=item.family==='plaster';
  if(item.form==='pier'||item.form==='corner'||item.form==='archCorner'||(item.form==='beam'&&item.axes.length!==1)){
    const w=item.form==='pier'?d*.98:d;
    const role=plaster&&(item.form==='beam'||item.form==='pier'||item.post)?'oak':'face';
    addBlock(parts,[w,h,w],V(half,h/2,half),role,null,half,high,seed);
    if(item.mold>0||plaster&&(item.rail||item.form==='beam'||item.form.includes('Corner'))){
      const t=Math.min(h*.19,.14);
      for(const [i,offset] of [0,.041,.077].entries()){
        const y=t*.43+offset*.81;
        if(y>=h/2)break;
        for(const base of [y,h-y])addBlock(parts,[w+.068-i*.017,t*.32,w+.068-i*.017],V(half,base,half),
          plaster?'oak':'dressing',null,half,high,seed);
      }
    }
  }
  for(const axis of item.axes){
    if(item.form.startsWith('arch'))solidArch(parts,item,axis,half,high,seed);
    else if(item.form==='beam'){
      const {block}=rig(parts,axis,half,high,seed);
      block(-half,half-(item.axes.length>1?d/2:0),0,h,d,plaster?'oak':'face');
      if(plaster)for(const k of [.033,h-.035])
        block(-half,half-(item.axes.length>1?d/2:0),k-.022,k+.022,d+.055,'oak');
    }else moldedBay(parts,item,axis,half,high,seed);
  }
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue='',geometryOnly=false}={}){
  const db=await spec,item=db.items[graphic];
  if(!item||!['high','low'].includes(lod)||!['new','aged'].includes(condition))throw new Error('无效物品、档位或材质。');
  const high=lod==='high', half=db.tileM*.5, seed=Number.parseInt(graphic,16);
  const parts=Object.fromEntries(Object.keys(labels).map(role=>[role,{position:[],normal:[],uv:[]}]));
  if(['marble','plaster'].includes(item.family))smoothStructure(parts,item,half,high,seed);
  else if(['log','wood'].includes(item.family))rodStructure(parts,item,half,high,seed);
  else if(['hide','rattan'].includes(item.family)){
    if(item.form==='corner'||item.form==='pier')roundTimber(parts,item.form==='pier'?item.depth:.174,item.height,
      [half,item.height/2,half],null,half,high);
    for(const axis of item.axes)weave(parts,item,axis,half,high,seed);
  }else masonryStructure(parts,item,half,high,seed);
  const meshes=await Promise.all(Object.entries(parts).filter(([,data])=>data.position.length).map(async([role,data])=>{
    const geometry=new THREE.BufferGeometry();
    for(const [key,values] of Object.entries(data))
      geometry.setAttribute(key,new THREE.Float32BufferAttribute(values,key==='uv'?2:3));
    if(item.shift||item.alongShift){
      geometry.translate((item.shift??0)*.6+(item.alongShift??0)*.35,0,-(item.shift??0)*.6+(item.alongShift??0)*.35);
    }
    const mesh=new THREE.Mesh(geometry,await finish(item,role,lod,condition,bare,geometryOnly));
    mesh.name=role;
    return mesh;
  }));
  const model=new THREE.Group();
  model.add(...meshes);
  model.name=`0x${graphic} · ${item.name}`;
  model.userData={graphic,lod,condition,hue:hue||null,version:db.version,pivotM:[0,0,0],heightZ:item.heightZ,
    collisionHeightM:item.heightZ*db.zUnitM,designHeightM:item.height,form:item.form,axes:item.axes};
  if(!bare&&hue){
    const prior=meshes.map(mesh=>mesh.material);
    for(const family of ['stone','wood','plaster'])applyComponentHue(model,family,hue);
    prior.forEach((mat,i)=>{if(mat!==meshes[i].material)mat.dispose();});
  }
  return model;
}

export function release(model){
  for(const mesh of model.children){mesh.geometry.dispose();mesh.material.dispose();}
}

export async function exportModel(graphic,lod,condition,hue='',geometryOnly=false){
  const model=await build(graphic,lod,condition,{hue,geometryOnly});
  try{return await new GLTFExporter().parseAsync(model,{binary:true});}
  finally{release(model);}
}
