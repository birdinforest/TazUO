import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';

export { addBlock, addPolygon, polygonStrip, joinPier, buildCorner, archSegment, windowBay,
  ordinaryBay, append, towerPart, shapedPanel, shapedColumn, roundTimber, panel, cave };

export const output = new URL('../../../art/item/0056-00eb-orthographic-v2/', import.meta.url);
export const spec = fetch(new URL('design.json', import.meta.url)).then(response => {
  if (!response.ok) throw new Error('无法读取砌体设计参数。');
  return response.json();
});
const loader = new THREE.TextureLoader();
const cache = new Map();
const labels = { stone: 'Masonry', dressing: 'Dressed edging', oak: 'Oak bond timber', wood:'Timber face',
  cut:'Exposed end grain', metal:'Brushed steel', red:'Red panel', green:'Green panel', yellow:'Amber panel', interior:'Shadowed rock interior', debris:'Dry debris' };
const fixedColors={red:'#a62917',green:'#559340',yellow:'#b98921',interior:'#211812',debris:'#a79474'};
const woodRoles=new Set(['oak','wood','cut']);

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

async function finish(item, role, lod, condition, bare, geometryOnly) {
  if (role === 'mortar' || role in fixedColors) {
    return new THREE.MeshStandardMaterial({
      name: role === 'mortar' ? 'Recessed joints' : labels[role],
      color: role==='mortar' ? bare?'#605b52':condition==='aged'?'#4a463a':'#625a4b' : fixedColors[role],
      roughness: role==='red'||role==='green'||role==='yellow'?.41:.93,
    });
  }
  const atlas = {stone:item.family,dressing:'trim',oak:'oak',wood:item.family,cut:'cut',metal:'metal'}[role];
  const textures=bare||geometryOnly?null:await maps(lod,condition,atlas);
  const relief=condition==='aged'?.73:.51;
  const color=bare?{stone:'#a49f93',dressing:'#c2baaa',oak:'#947b65',wood:'#a58e6e',cut:'#c1a985',metal:'#a1aab0'}[role]:
    ['stone','wood'].includes(role)?item.tone:'#ffffff';
  return new THREE.MeshStandardMaterial({
    name:labels[role],color,...textures,roughness:bare?.88:1,metalness:bare?0:1,
    normalScale:new THREE.Vector2(relief,relief),aoMapIntensity:.91,
    userData:{uvGroup:woodRoles.has(role)?'wood':role==='metal'?'steel':'mineral',hueChannel:'baseColor',
      atlas,condition,normalStrength:relief},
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
  const bevel = Math.min(w*.18, h*.18, d*(rounded ? .24 : .17), woodRoles.has(role) ? .013 :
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
    if (['stone','dressing'].includes(role) && high) {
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
  const vertices = high && role==='stone' ? outline.flatMap((point,i)=>[
    point,point.clone().lerp(outline[(i+1)%outline.length],.5),
  ]) : outline;
  const shape = new THREE.Shape(vertices);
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
  const rubble=item.family!=='brick';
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
  const gaps=item.family!=='brick'?.015:.009;
  let y=bottom;
  const weights=Array.from({length:rows},(_,i)=>item.family!=='brick'?[.88,1.10,.96,1.06][i%4]:[1,.98,1.02][i%3]);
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
  const reach = item.family!=='brick'?.302:.233;
  const core=d*.73;
  addBlock(parts,[core,item.height-.013,core],new THREE.Vector3(half+(item.ox??0),(item.height-.013)/2,half+(item.oz??0)),'mortar',null,half,false,seed);
  for(let r=0;r<item.courses;r++){
    const y0=item.height*r/item.courses+(r>.5?.009:0);
    const y1=item.height*(r+1)/item.courses-(r<item.courses-1?.009:0);
    const a=corner ? (r%2?reach:d*.50) : d*.5*[1,.93,1.02][r%3];
    const b=corner ? (r%2?d*.50:reach) : d*.5*[.97,1.01,.96][r%3];
    const ox=corner?d*.50:a,oz=corner?d*.50:b;
    addBlock(parts,[a+ox,y1-y0,b+oz],new THREE.Vector3(half+(ox-a)/2+(item.ox??0),(y1+y0)/2,half+(oz-b)/2+(item.oz??0)),
      'stone',null,half,high,seed+r*11);
  }
}

function buildCorner(parts,item,half,high,seed){
  const reach=item.family!=='brick'?.302:.233;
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
  const trimWidth=item.family!=='brick'?.095:.071;
  const edges=isHead ? [y=>limit[1](y)-trimWidth,limit[1]] : [limit[0],y=>limit[0](y)+trimWidth];
  const count=item.family!=='brick'?5:7;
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

function append(parts,geometry,role,position,normal,begin=0,end=geometry.attributes.position.count,uvGroup=role){
  const {position:points,normal:normals,uv}=geometry.attributes;
  const p=new THREE.Vector3(),n=new THREE.Vector3();
  const data=parts[role];
  for(let i=begin;i<end;i++){
    p.fromBufferAttribute(points,i); n.fromBufferAttribute(normals,i);
    position?.(p);normal?.(n);
    data.position.push(...p);data.normal.push(...n);
    const u=uv?.getX(i)??0, v=uv?.getY(i)??0;
    data.uv.push(uvGroup==='cut'?u*.96+.02:u,v);
  }
}

function towerPart(parts,item,half,high,seed){
  const wide=item.depth, edge=half-wide, middle=(half+edge)/2;
  const band=item.height/(item.courses||1);
  const mirrored=item.axes.includes('z');
  const bottom=item.minY??0;
  const isHead=item.form==='fortHead';
  const notch=item.form==='fortWindow';
  const local=-half+wide/2;
  if(notch){
    const frame={...item,sill:.65,spring:1.51,crown:2.03,opening:.375};
    windowBay(parts,frame,item.axes[0],wide/2,high,seed);
    // Thick ashlar bays are centred on their square map footprint.
    const delta=middle-wide/2;
    for(const data of Object.values(parts)) for(let i=0;i<data.position.length;i+=3){
      data.position[i]+=mirrored?delta:middle;
      data.position[i+2]+=mirrored?middle:delta;
    }
    return;
  }
  if(item.form==='fortCap'||isHead){
    const spanHigh=item.height-bottom;
    for(let r=0;r<item.courses;r++){
      const lo=bottom+r*spanHigh/item.courses,hi=bottom+(r+1)*spanHigh/item.courses;
      const baseWidth=isHead?wide*.34:wide;
      const width=y=>baseWidth+(wide-baseWidth)*clamp((y-bottom)/spanHigh,0,1)**(1.55+Math.abs(item.turn??0)*.27);
      const points=polygonStrip(lo,hi,y=>mirrored?edge:half-width(y),y=>mirrored?edge+width(y):half,high?8:5);
      addPolygon(parts,points,[],wide*(r===0?.90:1),'stone',mirrored?'z':'x',middle,seed+r,high);
    }
    return;
  }
  for(let r=0;r<item.courses;r++){
    const y0=r*band+(r?.011:0),y1=(r+1)*band-(r===item.courses-1?0:.011);
    const alternate=(r+Math.abs(item.turn??0))%2;
    const lower=item.form==='fortLeg' && r<item.courses-1;
    const width=lower?wide*(.76+.04*r):wide;
    const a=alternate?.41:.56;
    const boundary=[0,a,1];
    for(let i=0;i<2;i++)for(let j=0;j<2;j++){
      const px=boundary[i],qx=boundary[i+1],pz=boundary[1-j],qz=boundary[2-j];
      const x=half-width+(px+qx)*width*.5;
      const z=half-wide+(pz+qz)*wide*.5;
      addBlock(parts,[(qx-px)*width-.006,y1-y0,(qz-pz)*wide-.006],new THREE.Vector3(x,(y1+y0)/2,z),
        'stone',null,half,high,seed+r*5+i*3+j);
    }
    addBlock(parts,[width*.77,y1-y0+.012,wide*.77],new THREE.Vector3(half-width*.5,(y1+y0)/2,middle),
      'mortar',null,half,false,seed+r);
  }
}

function shapedPanel(parts,item,half,high,seed){
  for(const axis of item.axes){
    const w=item.span??1.16;
    const curve=x=>{
      const t=clamp((x+w/2)/w,0,1);
      if(item.form==='buttress')return item.height;
      return item.height*(item.form==='wedge'?.53+.47*(item.slope>0?t:1-t):.12+.88*(item.slope>0?t:1-t));
    };
    if(item.form==='buttress'){
      for(let r=0;r<item.courses;r++){
        const h=item.height/item.courses, inv=1-r/item.courses;
        const width=.125+.279*inv;
        const x=-half+.43*inv*(item.turn??1);
        addBlock(parts,[width,h-(r===0?.006:.012),item.depth*(.84+inv*.28)],new THREE.Vector3(x,h*(r+.5),0),
          'stone',axis,half,high,seed+r*7);
      }
      continue;
    }
    for(let r=0;r<item.courses;r++){
      const dy=item.height/item.courses,y0=r*dy+.004,y1=(r+1)*dy;
      const split=r%2?[0,.42,1]:[0,.27,.61,1];
      for(let j=0;j<split.length-1;j++){
        const l=-w/2+w*split[j]+.004,t=-w/2+w*split[j+1]-.004;
        const points=[new THREE.Vector2(l,y0),new THREE.Vector2(t,y0),new THREE.Vector2(t,Math.min(y1,curve(t))),
          new THREE.Vector2(l,Math.min(y1,curve(l)))];
        if(Math.min(curve(t),curve(l))<y0){
          const slope=(curve(t)-curve(l))/(t-l);
          if(Math.max(curve(t),curve(l))<=y0+.0001 || !slope)continue;
          const x=l+(y0-curve(l))/slope;
          if(curve(t)<curve(l)){points[1].set(x,y0);points.splice(2,1);}
          else{points[0].set(x,y0);points.pop();}
        }
        addPolygon(parts,points,[],item.depth,'stone',axis,half,seed+r*11+j,high);
      }
    }
  }
}

function shapedColumn(parts,item,half,high,seed) {
  for(let r=0;r<item.courses;r++){
    const t=r/item.courses, dy=item.height/item.courses;
    const width=THREE.MathUtils.lerp(item.foot,item.depth*.72,Math.min(1,t/(item.taper??.48)));
    const widthNext=THREE.MathUtils.lerp(item.foot,item.depth*.72,Math.min(1,(r+1)/item.courses/(item.taper??.48)));
    const geometry=new THREE.CylinderGeometry(widthNext/Math.SQRT2,width/Math.SQRT2,dy-.009,4,high?2:1,false)
      .rotateY(Math.PI*.25).toNonIndexed();
    geometry.translate(half,dy*(r+.5),half);
    append(parts,geometry,'stone',null,null);
    geometry.dispose();
  }
}

function roundTimber(parts,diameter,length,xyz,axis,half,high,upright=false,depth=diameter){
  const geometry=new THREE.CylinderGeometry(diameter*.495,diameter*.5,length,high?14:8,1,false).toNonIndexed();
  if(axis&&!upright)geometry.rotateZ(-Math.PI*.5);
  if(axis&&!upright)geometry.scale(1,1,depth/diameter);
  geometry.translate(...xyz);
  const pose=axis==='z'?p=>p.set(half-p.z,p.y,p.x):axis==='x'?p=>{p.z+=half;}:null;
  const normal=axis==='z'?n=>n.set(-n.z,n.y,n.x):null;
  for(const group of geometry.groups)append(parts,geometry,group.materialIndex?'cut':'wood',pose,normal,
    group.start,group.start+group.count);
  geometry.dispose();
}

function timberStructure(parts,item,half,high,seed){
  const isLog=item.family==='log',d=item.depth;
  const postWidth=isLog?.441:.128;
  const corner=item.form==='corner';
  const open=item.form==='window';
  const L=-(item.opening??0)/2,R=-L;
  for(const axis of item.axes){
    const a=-half+(item.end===-1&&item.post?postWidth/2:0);
    const b=half-(item.end===1&&item.post||corner?postWidth/2:0);
    const timber=(l,r,low,top,thick,role='wood',off=0)=> {
      if(r-l<.012||top-low<.012)return;
      addBlock(parts,[r-l,top-low,thick],new THREE.Vector3((l+r)/2,(low+top)/2,off),
        role,axis,half,high,seed+Math.round(l*73+top*53));
    };
    const fill=(l,r,y0,y1)=>timber(l+.002,r-.002,y0+.003,y1-.003,d*.57,'mortar');
    if(open){fill(a,b,0,item.sill);fill(a,b,item.crown,item.height);fill(a,L,item.sill,item.crown);fill(R,b,item.sill,item.crown);}
    else fill(a,b,0,item.height);
    if(isLog){
      const pitch=item.height/item.courses;
      for(let r=0;r<item.courses;r++){
        const y=(r+.5)*pitch;
        const diameter=Math.min(d,pitch*.99);
        const adjust=item.ends==='bare'?((r%2)?-.031:.011):0;
        const runs=open&&y+diameter*.5>item.sill+.025&&y-diameter*.5<item.crown-.027 ? [[a,L-.014],[R+.014,b]]:[[a,b]];
        for(const [l,t] of runs){
          if(t-l<.03)continue;
          const edge=item.ends==='bare'?adjust:0;
          roundTimber(parts,diameter,t-l+edge,[(l+t-edge)/2,y,0],axis,half,high,false,d);
        }
      }
    }else{
      const steps=[0,.179,.365,.564,.739,.872,1];
      for(let i=0;i<steps.length-1;i++){
        const l=a+(b-a)*steps[i],r=a+(b-a)*steps[i+1]-(i===steps.length-2?0:.006);
        const height=item.height-(i%3)*.004;
        if(open && r>L && l<R){
          timber(l,r,0,item.sill,d);timber(l,r,item.crown,height,d);
          if(l<L)timber(l,L,item.sill,item.crown,d);
          if(r>R)timber(R,r,item.sill,item.crown,d);
        }else timber(l,r,0,height,d);
      }
    }
    if(item.rails){
      const rail=Math.min(.123,item.height*.16);
      timber(a,b,.035,.035+rail,d+.029,'oak');
      timber(a,b,item.height-rail-.034,item.height-.034,d+.029,'oak');
    }
    if(open){
      const trim=isLog?.049:.032;
      const thickness=d+.026;
      for(const x of [L,R])timber(x-trim/2,x+trim/2,item.sill,item.crown,thickness,'oak');
      for(const y of [item.sill,item.crown])timber(L-trim/2,R+trim/2,y-trim/2,y+trim/2,thickness,'oak');
      if(item.bars)for(let i=1;i<=item.bars;i++){
        const x=THREE.MathUtils.lerp(L,R,i/(item.bars+1));
        timber(x-.014,x+.014,item.sill,item.crown,.081,'oak');
      }
    }
    if(item.end && item.post){
      if(isLog)roundTimber(parts,postWidth,item.height,[item.end*half,item.height/2,0],axis,half,high,true);
      else timber(item.end*half-postWidth/2,item.end*half+postWidth/2,0,item.height,d+.038,'oak');
    }
  }
  if(corner || item.form==='pier'){
    if(isLog)roundTimber(parts,item.form==='pier'?d:postWidth,item.height,[half,item.height/2,half],null,half,high);
    else {
      const width=item.form==='pier'?d:postWidth;
      addBlock(parts,[width,item.height,width],new THREE.Vector3(half,item.height/2,half),'wood',null,half,high,seed);
      if(item.rails&&!corner)for(const y of [.077,item.height-.077])
        addBlock(parts,[width+.024,.075,width+.024],new THREE.Vector3(half,y,half),'oak',null,half,high,seed);
    }
  }
}

function panel(parts,item,half,high,seed){
  const add=(w,h,d,x,y,z,role)=>addBlock(parts,[w,h,d],new THREE.Vector3(x,y,z),role,'z',half,high,seed);
  add(1.16,item.height,item.depth,0,item.height/2,0,'metal');
  for(const z of [-1,1]){
    const face=z*(item.depth*.5+.015);
    for(const height of [.135,.70,1.63,2.37])add(1.14,.053,.038,0,height,face,'metal');
    add(.96,.59,.04,0,1.17,face,'interior');
    for(const [index,color] of ['green','yellow','red'].entries()){
      const x=-.302+index*.302;
      const py=color==='green'?1.27:color==='yellow'?1.12:1.19;
      add(.261,.307,.053,x,py,face,color);
      for(const row of [0,1,2])for(const col of [0,1]){
        if((row+col+index)%3===2)continue;
        add(.052,.055,.061,x-.064+col*.12,py-.098+row*.10,face,
          (index+row+col)%4?'metal':color);
      }
    }
  }
}

function cave(parts,item,high,seed){
  const outside=[[-2.70,0],[-3.51,1.04],[-3.60,6.46],[-3.33,item.height],[-1.76,item.height-.15],
    [.23,item.height],[2.26,item.height-.24],[3.53,item.height-.06],[3.52,2.07],[3.22,.82],[2.61,.01]];
  const hole=[[-1.48,.95],[-1.98,1.65],[-1.74,2.74],[-1.82,3.76],[-1.56,4.86],[-1.23,6.03],
    [-.72,7.12],[-.29,7.64],[.22,7.30],[.63,6.40],[.91,5.36],[1.19,4.45],[1.55,3.55],[1.81,2.39],[2.09,.98]];
  const toPoints=points=>points.map(([x,y])=>new THREE.Vector2(x,y));
  addPolygon(parts,toPoints(outside),[toPoints(hole)],item.depth,'stone','x',0,seed,high);
  // Sculpt the lip with irregular shoulders and a darker inner roll around the entrance.
  const rim=hole.map(([x,y],i)=>[x*1.23+(i%3-1)*.095,4.06+(y-4.06)*1.096,
    1.49+Math.sin(i*2.21)*.10]);
  const inner=hole.map(([x,y],i)=>[x,y,1.78+Math.sin(i*1.75)*.26]);
  const throat=hole.map(([x,y],i)=>[x*.94,4.00+(y-4.00)*.985,.57+Math.cos(i*1.51)*.24]);
  const connect=(a,b,role)=>{
    for(let i=0;i<a.length;i++){
      const j=(i+1)%a.length;
      if(i===a.length-1)continue;
      const g=new THREE.BufferGeometry();
      g.setAttribute('position',new THREE.Float32BufferAttribute([...a[i],...b[i],...b[j],...a[i],...b[j],...a[j]],3));
      g.setAttribute('uv',new THREE.Float32BufferAttribute([.04,0,.24,0,.24,1,.04,0,.24,1,.04,1],2));
      g.computeVertexNormals();append(parts,g,role);g.dispose();
    }
  };
  connect(rim,inner,'stone');
  connect(inner,throat,'stone');
  const back=new THREE.ExtrudeGeometry(new THREE.Shape(toPoints(hole)),{depth:.14,bevelEnabled:false});
  back.translate(0,0,-item.depth/2+.025);
  append(parts,back,'interior');
  back.dispose();
  addBlock(parts,[3.91,.24,1.71],new THREE.Vector3(.13,.82,.88),'debris',null,0,high,seed);
  for(let i=0;i<(high?19:11);i++){
    const x=-1.51+(i*31%324)/100,z=.16+(i*57%113)/100,y=.97+(i*7%15)/100;
    const length=.13+(i*11%28)/100;
    const debris=new THREE.BoxGeometry(length,.037,.057).toNonIndexed().rotateY(i*2.399);
    debris.translate(x,y,z);
    append(parts,debris,i%3?'debris':'stone');
    debris.dispose();
  }
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue='',geometryOnly=false}={}){
  const design=await spec,item=design.items[graphic];
  if(!item||!['high','low'].includes(lod)||!['aged','new'].includes(condition))throw new Error('无效的构件或材质版本。');
  const half=design.tileM/2,high=lod==='high',seed=Number.parseInt(graphic,16);
  const parts=Object.fromEntries([...Object.keys(labels),'mortar'].map(role=>[role,{position:[],normal:[],uv:[]}]));
  if(['log','plank'].includes(item.family))timberStructure(parts,item,half,high,seed);
  else if(item.form.startsWith('fort'))towerPart(parts,item,half,high,seed);
  else if(item.form==='panel')panel(parts,item,half,high,seed);
  else if(item.form==='cave')cave(parts,item,high,seed);
  else if(item.form==='corner')buildCorner(parts,item,half,high,seed);
  else if(item.form==='pier')joinPier(parts,item,half,high,seed,false);
  else if(item.form==='column')shapedColumn(parts,item,half,high,seed);
  else if(item.form==='keystone'){
    const block=new THREE.ExtrudeGeometry(new THREE.Shape([[-.29,.04],[.25,.04],[.24,.325],[.16,.53],[-.22,.53]]
      .map(pair=>new THREE.Vector2(...pair))),{depth:item.depth,bevelEnabled:high,
      bevelThickness:.008,bevelSize:.009,bevelSegments:1});
    block.translate(0,0,-item.depth*.5).rotateY(item.turn*Math.PI/4).translate(half,0,half);
    append(parts,block,'stone');block.dispose();
  } else if(['slope','wedge','buttress'].includes(item.form))shapedPanel(parts,item,half,high,seed);
  else {
    if(item.form==='archCorner')joinPier(parts,item,half,high,seed,false);
    for(const axis of item.axes){
      if(item.form.startsWith('arch'))archSegment(parts,item,axis,half,high,seed);
      else if(['window','loop','slit'].includes(item.form))windowBay(parts,item,axis,half,high,seed);
      else ordinaryBay(parts,item,axis,half,high,seed);
    }
  }
  const meshes=await Promise.all(Object.entries(parts).filter(([,data])=>data.position.length).map(async ([role,data])=>{
    // Secret-door leaves keep the visible wall pattern, with a subtle reveal where the stone leaf meets its side.
    if(item.form==='secret'){
      for(let i=0;i<data.position.length;i+=3){
        if(item.sideShift){data.position[i]-=.32;data.position[i+2]+=.18;}
        if(role==='stone')data.position[i]+=(data.position[i+2]>.22?.009:-.004);
      }
    }
    const geometry=new THREE.BufferGeometry();
    for(const [attr,values] of Object.entries(data))geometry.setAttribute(attr,new THREE.Float32BufferAttribute(values,attr==='uv'?2:3));
    const mesh=new THREE.Mesh(geometry,await finish(item,role,lod,condition,bare,geometryOnly));
    mesh.name=role;
    return mesh;
  }));
  const model=new THREE.Group();
  model.name=`0x${graphic} · ${item.name}`;
  model.add(...meshes);
  model.userData={graphic,lod,condition,version:design.version,hue:hue||null,pivotM:[0,0,0],form:item.form,
    heightZ:item.heightZ,collisionHeightM:item.heightZ*design.zUnitM,designHeightM:item.height,axes:item.axes};
  if(!bare&&hue){
    const old=meshes.map(mesh=>mesh.material);
    for(const family of ['stone','wood','detail']) {
      if(family==='detail'){
        const plate=meshes.find(mesh=>mesh.name==='metal');
        if(plate)applyComponentHue(plate,family,hue);
      }else applyComponentHue(model,family,hue);
    }
    old.forEach((material,i)=>{if(material!==meshes[i].material)material.dispose();});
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
