import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';

export const output = new URL('../../../art/item/0024-0055-orthographic-v2/', import.meta.url);
export const spec = fetch(new URL('design.json', import.meta.url)).then(response => {
  if (!response.ok) throw new Error('无法读取砌体设计参数。');
  return response.json();
});
const loader = new THREE.TextureLoader();
const cache = new Map();
const labels = { stone: 'Masonry', dressing: 'Dressed edging', oak: 'Oak bond timber' };

function maps(lod, condition, material) {
  const stem = `textures/${lod}/${material}-${condition}`;
  if (!cache.has(stem)) {
    cache.set(stem, Promise.all(['albedo', 'normal', 'orm'].map(channel =>
      loader.loadAsync(new URL(`${stem}-${channel}.png`, output).href))).then(([map, normalMap, orm]) => {
      map.colorSpace = THREE.SRGBColorSpace;
      for (const texture of [map, normalMap, orm]) texture.anisotropy = 8;
      return { map, normalMap, aoMap: orm, roughnessMap: orm, metalnessMap: orm };
    }).catch(error => {
      cache.delete(stem);
      throw error;
    }));
  }
  return cache.get(stem);
}

async function finish(item, role, lod, condition, bare) {
  if (role === 'mortar') {
    return new THREE.MeshStandardMaterial({
      name: 'Recessed lime joints', color: bare ? '#605b52' : condition === 'aged' ? '#4a463a' : '#625a4b', roughness: .96,
    });
  }
  const textures = bare ? null : await maps(lod, condition, role === 'stone' ? item.family : role === 'dressing' ? 'trim' : role);
  const relief = condition === 'aged' ? .71 : .50;
  return new THREE.MeshStandardMaterial({
    name: labels[role], color: bare ? { stone: '#a49f93', dressing: '#c2baaa', oak: '#947b65' }[role] : role === 'stone' ? item.tone : '#ffffff',
    ...textures, roughness: textures ? 1 : .88, metalness: textures ? 1 : 0,
    normalScale: new THREE.Vector2(relief, relief),
    userData: { uvGroup: role === 'oak' ? 'wood' : 'mineral', hueChannel: 'baseColor', condition },
  });
}

function lowStone(w, h, d, bevel) {
  const x = w / 2, y = h / 2;
  const points = [[-x + bevel, -y], [x - bevel * .76, -y], [x, -y + bevel * .78],
    [x, y - bevel], [x - bevel * .82, y], [-x + bevel * .67, y], [-x, y - bevel], [-x, -y + bevel]];
  const shape = new THREE.Shape(points.map(([u, v]) => new THREE.Vector2(u, v)));
  return new THREE.ExtrudeGeometry(shape, { depth: d, bevelEnabled: false }).translate(0, 0, -d / 2);
}

function addBlock(parts, dimensions, center, role, axis, half, high, seed, rounded = false) {
  const [w, h, d] = dimensions;
  const solid = role === 'mortar';
  const bevel = Math.min(w*.18, h*.18, d*(rounded ? .24 : .17), role === 'oak' ? .013 :
    (rounded ? .045 : .017) + (seed % 5)*.005);
  const geometry = solid ? new THREE.BoxGeometry(w, h, d).toNonIndexed() : high ?
    new RoundedBoxGeometry(w, h, d, 1, bevel) : lowStone(w, h, d, bevel*.81);
  const { position, normal } = geometry.attributes;
  const p = new THREE.Vector3(), n = new THREE.Vector3();
  const data = parts[role], band = role === 'stone' ? seed % 4 : 0;
  const bands = role === 'stone' ? 4 : 1;
  for (let i = 0; i < position.count; i++) {
    p.fromBufferAttribute(position, i);
    n.fromBufferAttribute(normal, i);
    const [x, y, z] = p;
    const nx = Math.abs(n.x), ny = Math.abs(n.y), nz = Math.abs(n.z);
    const u = nx > nz && nx > ny ? z/d : x/w;
    const v = ny > nz && ny > nx ? z/d : y/h;
    data.uv.push((band+.5+u*.93)/bands, .5+v*.94);
    if (role !== 'oak' && !solid && high) {
      // Slightly irregular face planes. Contact extrema remain fixed.
      const wave = Math.sin(x*29 + y*23 + z*31 + seed*.61);
      p.x += (1 - Math.abs(2*x/w))*wave*.008;
      p.y += (1 - Math.abs(2*y/h))*wave*.010;
      p.z += (1 - Math.abs(2*z/d))*wave*.012;
    }
    p.add(center);
    if (axis === 'x') p.z += half;
    if (axis === 'z') {
      p.set(half - p.z, p.y, p.x);
      n.set(-n.z, n.y, n.x);
    }
    data.position.push(...p);
    data.normal.push(...n);
  }
  geometry.dispose();
}

const clamp = THREE.MathUtils.clamp;

function addPolygon(parts, points, holes, depth, role, axis, half, seed, high) {
  const outline = points.filter((p, i) => !i || p.distanceToSquared(points[i-1]) > 1e-12);
  if (outline.length < 3 || Math.abs(THREE.ShapeUtils.area(outline)) < .000025) return;
  const shape = new THREE.Shape(outline);
  shape.holes = holes.map(hole=>new THREE.Path(hole));
  const geometry = new THREE.ExtrudeGeometry(shape,{depth,bevelEnabled:false}).translate(0,0,-depth/2);
  geometry.computeBoundingBox();
  const {min,max}=geometry.boundingBox;
  const w=Math.max(.025,max.x-min.x), h=Math.max(.025,max.y-min.y);
  const {position,normal}=geometry.attributes;
  const data=parts[role];
  const band=role==='stone'?seed%4:0, bands=role==='stone'?4:1;
  const p=new THREE.Vector3(), n=new THREE.Vector3();
  for(let i=0;i<position.count;i++){
    p.fromBufferAttribute(position,i);
    n.fromBufferAttribute(normal,i);
    const x=p.x,y=p.y,z=p.z;
    const side = Math.abs(n.z)<.1;
    const u=side ? z/depth+.5 : (x-min.x)/w;
    const v=(y-min.y)/h;
    data.uv.push((band+.035+.93*u)/bands,.035+.93*v);
    if (high && role === 'stone' && Math.abs(n.z) > .9) {
      // Small face relief tapers to zero near the measured boundary.
      const envelope = Math.max(0, 4*u*(1-u)*4*v*(1-v));
      p.z += envelope * .009 * Math.sin(x*43+y*39+seed*.61);
    }
    if(axis==='z'){
      p.set(half-p.z,p.y,p.x);
      n.set(-n.z,n.y,n.x);
    }else p.z+=half;
    data.position.push(...p);
    data.normal.push(...n);
  }
  geometry.dispose();
}

function polygonStrip(lo,hi,left,right,steps){
  const lefts=[], rights=[];
  const positive = y => right(y)-left(y) > .0008;
  const add = y => {
    lefts.push(new THREE.Vector2(left(y),y));
    rights.push(new THREE.Vector2(right(y),y));
  };
  if(positive(lo)) add(lo);
  let prior=lo;
  for(let i=1;i<=steps;i++){
    const y=THREE.MathUtils.lerp(lo,hi,i/steps);
    if(positive(y)!==positive(prior)){
      let a=prior,b=y;
      for(let j=0;j<14;j++){
        const mid=(a+b)/2;
        if(positive(mid)===positive(prior)) a=mid;
        else b=mid;
      }
      add(positive(y)?b:a);
    }
    if(positive(y)) add(y);
    prior=y;
  }
  return [...lefts,...rights.reverse()];
}

function coordinates(item, r, seed, axis, half, end){
  const rubble=item.family==='rubble';
  const variants=rubble?[[0,.40,1],[0,.22,.67,1],[0,.56,1],[0,.31,.75,1]]:
    [[0,.33,.66,1],[0,.16,.48,.80,1],[0,.31,.63,1],[0,.13,.45,.77,1]];
  const n=(seed + r*3 + (axis==='z'?2:0))%4;
  return variants[n].map(f=>THREE.MathUtils.lerp(-half,end,f));
}

function addCourses(parts, {item,axis,half,a,b,bottom,top,high,seed,rows,flank=null,limit=null}){
  const mortarDepth=item.depth*.74;
  const baseRole='stone';
  // Limit describes the retained span at any height for an arch segment.
  if(limit){
    const poly=polygonStrip(bottom+.003,top-.002,limit[0],limit[1],24);
    addPolygon(parts,poly,[],mortarDepth,'mortar',axis,half,seed,false);
  }else if(!flank){
    addBlock(parts,[b-a-.005,top-bottom-.015,mortarDepth],
      new THREE.Vector3((a+b)/2,(bottom+top-.011)/2,0),'mortar',axis,half,false,seed);
  }
  const gaps=item.family==='rubble'?.015:.009;
  let y=bottom;
  const weights=Array.from({length:rows},(_,i)=>item.family==='rubble'?[.88,1.10,.96,1.06][i%4]:[1,.98,1.02][i%3]);
  const sum=weights.reduce((n,w)=>n+w,0);
  for(let r=0;r<rows;r++){
    const next=y+(top-bottom)*weights[r]/sum;
    const lo=r===0?y:y+gaps*.46;
    const hi=r===rows-1?next:next-gaps*.53;
    const edge=coordinates(item,r,seed,axis,half,b).map(x=>Math.max(a,x));
    const breaks=flank ? [...new Set([lo,...[item.sill,item.crown].filter(h=>lo<h && h<hi),hi])] : [lo,hi];
    for(let i=0;i<edge.length-1;i++){
      const l=edge[i]+(i===0?0:gaps*.45), t=edge[i+1]-(i===edge.length-2?0:gaps*.47);
      if(t-l<.026) continue;
      const k=seed+r*13+i*9+(axis==='z'?1:0);
      const toe=item.form==='plinth' && r<2 && (item.footing===1?t>.27:l<-.27);
      const thick=item.depth*([.96,1,.94,.99][k%4])+(toe?(r===0?.040:.016):0);
      for(let s=0;s<breaks.length-1;s++){
        const y0=breaks[s],y1=breaks[s+1];
        const clipped=flank && (y0+y1)/2>item.sill && (y0+y1)/2<item.crown;
        if(clipped || limit){
          const spans=clipped ? [[()=>l,h=>Math.min(t,-flank(h))],[h=>Math.max(l,flank(h)),()=>t]] :
            [[h=>Math.max(l,limit[0](h)),h=>Math.min(t,limit[1](h))]];
          for(const [left,right] of spans){
            const poly=polygonStrip(y0,y1,left,right,high?8:5);
            addPolygon(parts,poly,[],thick,baseRole,axis,half,k,high);
          }
        }else{
          addBlock(parts,[t-l,y1-y0,thick],new THREE.Vector3((l+t)/2,(y0+y1)/2,toe?.011:0),
            baseRole,axis,half,high,k,item.roundTop && r===rows-1);
        }
      }
    }
    y=next;
  }
}

function joinPier(parts, item, half, high, seed, corner){
  const d=item.depth;
  const reach = item.family==='rubble'?.302:.233;
  const core=d*.73;
  addBlock(parts,[core,item.height-.013,core],new THREE.Vector3(half,(item.height-.013)/2,half),'mortar',null,half,false,seed);
  for(let r=0;r<item.courses;r++){
    const y0=item.height*r/item.courses+(r>.5?.009:0);
    const y1=item.height*(r+1)/item.courses-(r<item.courses-1?.009:0);
    const a=corner ? (r%2?reach:d*.50) : d*.5*[1,.93,1.02][r%3];
    const b=corner ? (r%2?d*.50:reach) : d*.5*[.97,1.01,.96][r%3];
    const ox=corner?d*.50:a,oz=corner?d*.50:b;
    addBlock(parts,[a+ox,y1-y0,b+oz],new THREE.Vector3(half+(ox-a)/2,(y1+y0)/2,half+(oz-b)/2),
      'stone',null,half,high,seed+r*11);
  }
}

function buildCorner(parts,item,half,high,seed){
  const reach=item.family==='rubble'?.302:.233;
  const d=item.depth;
  joinPier(parts,item,half,high,seed,true);
  for(const axis of item.axes){
    addBlock(parts,[2*half-d*.27,item.height-.017,d*.74],
      new THREE.Vector3(-d*.135,(item.height-.017)/2,0),'mortar',axis,half,false,seed);
    for(let r=0;r<item.courses;r++){
      const b=half-((r%2)===(axis==='x'?1:0)?reach:d*.5);
      const y0=item.height*r/item.courses+(r>.5?.008:0);
      const y1=item.height*(r+1)/item.courses-(r<item.courses-1?.008:0);
      const breaks=coordinates(item,r,seed,axis,half,b);
      for(let i=0;i<breaks.length-1;i++){
        const a=breaks[i]+(i===0?0:.006),e=breaks[i+1]-(i<breaks.length-2?.006:0);
        const k=seed+r*11+i*7;
        addBlock(parts,[e-a,y1-y0,d*[.97,1,.94][k%3]],new THREE.Vector3((a+e)/2,(y1+y0)/2,0),
          'stone',axis,half,high,k);
      }
    }
  }
}

function archSegment(parts,item,axis,half,high,seed){
  const isHead=item.form==='archHead', bottom=item.minY??0;
  const start=item.spring??bottom, height=item.height;
  const end=half-(item.form==='archCorner'?item.depth*.40:0);
  const rise=y=>1-Math.sqrt(Math.max(0,1-clamp((y-start)/(height-start),0,1)**2));
  const span=y=>item.foot+(end+half+(item.tip??0)-item.foot)*rise(y);
  const limit=isHead ? [()=>-half,y=>-half+span(y)] : [y=>end-span(y),()=>end];
  addCourses(parts,{item,axis,half,a:-half,b:isHead?half+(item.tip??0):end,bottom,top:height,high,seed,rows:item.courses,limit});
  const trimStart=isHead?bottom+.054:start+.063;
  const trimWidth=item.family==='rubble'?.095:.071;
  const edges=isHead ? [y=>limit[1](y)-trimWidth,limit[1]] : [limit[0],y=>limit[0](y)+trimWidth];
  const count=item.family==='rubble'?5:7;
  for(let j=0;j<count;j++){
    const lo=THREE.MathUtils.lerp(trimStart,height,j/count)+.007;
    const hi=THREE.MathUtils.lerp(trimStart,height,(j+1)/count)-.007;
    addPolygon(parts,polygonStrip(lo,hi,...edges,high?7:4),[],item.depth+.015,'dressing',axis,half,seed+j,false);
  }
}

function windowBay(parts,item,axis,half,high,seed){
  const radius=item.opening/2;
  const halfOpening=y=>y<=item.spring?radius:radius*Math.sqrt(Math.max(0,1-((y-item.spring)/(item.crown-item.spring))**2));
  const hole=polygonStrip(item.sill,item.crown-.0003,y=>-halfOpening(y),y=>halfOpening(y),32);
  const outline=[[-half+.003,.002],[half-.003,.002],[half-.003,item.height-.012],[-half+.003,item.height-.012]]
    .map(([x,y])=>new THREE.Vector2(x,y));
  addPolygon(parts,outline,[hole],item.depth*.72,'mortar',axis,half,seed,false);
  addCourses(parts,{item,axis,half,a:-half,b:half,bottom:0,top:item.height,high,seed,rows:item.courses,flank:halfOpening});
  addBlock(parts,[item.opening+.13,.085,item.depth+.052],new THREE.Vector3(0,item.sill-.044,0),
    'dressing',axis,half,high,seed);
  // The voussoirs trace the original curved reveal with an open centre.
  const ring=.076, segments=high?9:7;
  for(let j=0;j<segments;j++){
    const a=j*Math.PI/segments+.012,b=(j+1)*Math.PI/segments-.012;
    const at=(angle,out)=>new THREE.Vector2((radius+(out?ring:0))*Math.cos(angle),
      item.spring+(item.crown-item.spring+(out?ring:0))*Math.sin(angle));
    const wedge=[at(a,false),at(b,false),at(b,true),at(a,true)];
    addPolygon(parts,wedge,[],item.depth+.021,'dressing',axis,half,seed+j,false);
  }
}

function ordinaryBay(parts,item,axis,half,high,seed){
  const timber=.152;
  const a=-half+(item.end===-1?timber*.5:0);
  const b=half-(item.end===1?timber*.5:0);
  addCourses(parts,{item,axis,half,a,b,bottom:0,top:item.height,high,seed,rows:item.courses});
  if(item.end){
    addBlock(parts,[timber,item.height,item.depth+.037],new THREE.Vector3(item.end*half,item.height/2,0),
      'oak',axis,half,high,seed);
  }
  if(item.form==='relief'){
    for(const x of [-.35,0,.35]){
      const y=item.height*.49,t=.115;
      const points=[[x-t,y],[x,y+t*.73],[x+t,y],[x,y-t*.73]].map(([u,v])=>new THREE.Vector2(u,v));
      // Setting these accents across the masonry lets both visible faces keep the same carving.
      addPolygon(parts,points,[],item.depth+.034,'dressing',axis,half,seed,false);
    }
  }
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue=''}={}){
  const design=await spec,item=design.items[graphic];
  if(!item || !['high','low'].includes(lod) || !['aged','new'].includes(condition))throw new Error('无效的构件或材质版本。');
  const half=design.tileM*.5, high=lod==='high', seed=Number.parseInt(graphic,16);
  const parts=Object.fromEntries(['stone','dressing','oak','mortar'].map(role=>[role,{position:[],normal:[],uv:[]}]));
  if(item.form==='corner')buildCorner(parts,item,half,high,seed);
  else if(item.form==='pier')joinPier(parts,item,half,high,seed,false);
  else{
    if(item.form==='archCorner')joinPier(parts,item,half,high,seed,false);
    for(const axis of item.axes){
      if(item.form.startsWith('arch'))archSegment(parts,item,axis,half,high,seed);
      else if(item.form==='window')windowBay(parts,item,axis,half,high,seed);
      else ordinaryBay(parts,item,axis,half,high,seed);
    }
  }
  const meshes=await Promise.all(Object.entries(parts).filter(([,data])=>data.position.length).map(async ([role,data])=>{
    const meshGeometry=new THREE.BufferGeometry();
    for(const [attr,values] of Object.entries(data))meshGeometry.setAttribute(attr,new THREE.Float32BufferAttribute(values,attr==='uv'?2:3));
    const mesh=new THREE.Mesh(meshGeometry,await finish(item,role,lod,condition,bare));
    mesh.name=role;
    return mesh;
  }));
  const model=new THREE.Group();
  model.name=`0x${graphic} · ${item.form}`;
  model.add(...meshes);
  model.userData={graphic,lod,condition,version:design.version,hue:hue||null,pivotM:[0,0,0],form:item.form,
    heightZ:item.heightZ,collisionHeightM:item.heightZ*design.zUnitM,visibleMinM:item.minY??0,visibleMaxM:item.height,axes:item.axes};
  if(!bare && hue){
    const old=meshes.map(mesh=>mesh.material);
    for(const family of ['stone','wood'])applyComponentHue(model,family,hue);
    old.forEach((material,i)=>{if(material!==meshes[i].material)material.dispose();});
  }
  return model;
}

export function release(model){
  for(const mesh of model.children){
    mesh.geometry.dispose();
    mesh.material.dispose();
  }
}

export async function exportModel(graphic,lod,condition,hue){
  const model=await build(graphic,lod,condition,{hue});
  try{return await new GLTFExporter().parseAsync(model,{binary:true});}
  finally{release(model);}
}
