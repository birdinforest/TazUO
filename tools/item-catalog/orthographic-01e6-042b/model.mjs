import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { addBlock, addPolygon, append, roundTimber, joinPier, buildCorner, ordinaryBay, archSegment, windowBay,
  shapedPanel, towerPart, panel, cave } from '../orthographic-0056-00eb/model.mjs';
import { rig, moldedBay, smoothStructure, pillar, solidArch } from '../orthographic-00ec-01e5/model.mjs';

export const output=new URL('../../../art/item/01e6-042b-orthographic-v2/',import.meta.url);
export const spec=fetch(new URL('design.json',import.meta.url)).then(r=>r.json());
const cache=new Map(),loader=new THREE.TextureLoader();
const V=(x,y,z)=>new THREE.Vector3(x,y,z),P=(x,y)=>new THREE.Vector2(x,y);
const lerp=THREE.MathUtils.lerp;
const rect=(l,r,b,t)=>[P(l,b),P(r,b),P(r,t),P(l,t)];
const roles=['stone','face','dressing','quoin','oak','wood','cut','frieze','mortar','metal','interior','red','green','yellow',
  'debris','fabric','leather','rope','bone','gem','art','soil','glassDark','glassBlue','reed','skin','lashing','carpet','paper','water'];
const labels={stone:'Masonry',face:'Wall skin',dressing:'Cut edging',quoin:'Sandstone quoin',oak:'Oak frame',wood:'Timber',cut:'End grain',
  frieze:'Engraved border',mortar:'Recessed joints',metal:'Metal',interior:'Deep shade',red:'Red button',
  green:'Green button',yellow:'Amber button',debris:'Natural debris',fabric:'Dyed textile',leather:'Hide',
  rope:'Lashing',bone:'Bone patina',gem:'Faceted stone',art:'Painted panel',soil:'Cave ground',glassDark:'Smoke glass',
  glassBlue:'Blue glass',reed:'Rattan',skin:'Skin',lashing:'Lashing',carpet:'Carpet',paper:'Parchment',water:'Waterline'};
const plainColors={mortar:'#4f493f',interior:'#1e1815',red:'#a83223',green:'#4d783c',yellow:'#c89c36',
  debris:'#8c7959',water:'#387b8e',glassDark:'#475b59',glassBlue:'#8fbfc6'};

async function maps(lod,condition,atlas){
  const stem=`textures/${lod}/${atlas}-${condition}`;
  if(!cache.has(stem)){
    cache.set(stem,Promise.all(['albedo','normal','orm'].map(name=>loader.loadAsync(new URL(`${stem}-${name}.png`,output).href)))
      .then(([map,normalMap,orm])=>{
        map.colorSpace=THREE.SRGBColorSpace;
        for(const texture of [map,normalMap,orm])texture.anisotropy=8;
        return {map,normalMap,aoMap:orm,roughnessMap:orm,metalnessMap:orm};
      }).catch(error=>{cache.delete(stem);throw error;}));
  }
  return cache.get(stem);
}

async function material(item,role,lod,condition,bare,geometryOnly){
  const label=labels[role];
  if(role in plainColors){
    const translucent=role.startsWith('glass')||role==='water';
    return new THREE.MeshStandardMaterial({name:label,color:plainColors[role],roughness:translucent?.28:.94,
      transparent:translucent,opacity:translucent?.58:1,depthWrite:!translucent,side:translucent?THREE.DoubleSide:THREE.FrontSide});
  }
  const masonry={stone:item.moss?'moss':'rubble',ivory:'ivory',block:'block',sand:'sand',marble:'marble',plaster:item.worn?'worn':'plaster',cave:'cave'};
  const atlases={stone:masonry[item.family]??'rubble',face:masonry[item.family]??'plaster',quoin:'quoin',dressing:item.family==='sand'||item.family==='ivory'?'quoin':'trim',
    oak:'oak',wood:item.family==='bamboo'?'bamboo':item.family==='palisade'?'log':'oak',cut:'cut',
    frieze:'engraved',metal:'metal',fabric:'cloth',leather:'hide',rope:'rope',bone:'ivory-bone',
    gem:'glass',art:`art${item.motif??0}`,soil:'earth',reed:'bamboo',skin:'hide',lashing:'rope',carpet:'carpet',paper:'paper'};
  const atlas=atlases[role];
  const textures=bare||geometryOnly?null:await maps(lod,condition,atlas);
  const strength=condition==='aged'?.72:.49;
  const wood=['wood','oak','cut','rope','leather','reed','skin','lashing','fabric','carpet','paper'].includes(role);
  const isGeoSurface=['stone','face','dressing','quoin','frieze','soil','bone'].includes(role);
  const tint=role==='fabric'?item.shade??'#79796c':role==='carpet'?'#651a16':role==='gem'?(item.palette??(item.form==='crystal'?'#81cf69':item.color)):
    (['stone','face','soil','wood'].includes(role)?item.tone:'#ffffff');
  return new THREE.MeshStandardMaterial({name:label,color:bare?wood?'#9a8566':'#aba296':tint,...textures,
    metalness:bare?0:1,roughness:bare?.88:1,aoMapIntensity:.88,
    normalScale:new THREE.Vector2(strength,strength),side:role==='fabric'?THREE.DoubleSide:THREE.FrontSide,
    userData:{atlas,uvGroup:wood?'wood':isGeoSurface?'mineral':'detail',hueChannel:'baseColor',condition,normalStrength:strength}});
}

function helpers(parts,high,seed) {
  function place(geometry,role,center=[0,0,0],rotation=null){
    if(rotation)geometry.applyQuaternion(rotation);
    geometry.translate(...center);append(parts,geometry,role);geometry.dispose();
  }
  function box(size,center,role,r=.012){
    const [w,h,d]=size;
    const geometry=high&&r>0?new RoundedBoxGeometry(w,h,d,1,Math.min(r,w*.19,h*.19,d*.19)):
      new THREE.BoxGeometry(w,h,d).toNonIndexed();
    place(geometry,role,center);
  }
  function beam(start,end,width,role,round=true){
    const a=V(...start),b=V(...end),v=b.clone().sub(a);
    const len=v.length();if(len<.005)return;
    const geometry=round?new THREE.CylinderGeometry(width*.44,width*.50,len,high?9:6).toNonIndexed():
      new THREE.BoxGeometry(width,len,width).toNonIndexed();
    place(geometry,role,a.lerp(b,.5).toArray(),new THREE.Quaternion().setFromUnitVectors(V(0,1,0),v.normalize()));
  }
  function ellipsoid(center,size,role,shape='round'){
    const geometry=shape==='round'?new THREE.SphereGeometry(1,high?12:8,high?9:6).toNonIndexed():
      new THREE.IcosahedronGeometry(1,high?1:0);
    geometry.scale(...size);place(geometry,role,center);
  }
  function rubble(center,size,variant=0,role='stone'){
    const geometry=new THREE.IcosahedronGeometry(1,high?1:0);
    const p=geometry.attributes.position;
    for(let i=0;i<p.count;i++){
      const x=p.getX(i),y=p.getY(i),z=p.getZ(i);
      const jitter=1+Math.sin(x*11+y*19+z*7+seed+variant*.92)*.13;
      p.setXYZ(i,x*size[0]*jitter,y*size[1]*jitter,z*size[2]*jitter);
    }
    geometry.computeVertexNormals();place(geometry,role,center);
  }
  return {place,box,beam,ellipsoid,rubble};
}

function shapePatch(parts,role,rows,cols,point,axis,half){
  const arrays=[];
  for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){
    const p=[[i/cols,j/rows],[(i+1)/cols,j/rows],[(i+1)/cols,(j+1)/rows],[i/cols,(j+1)/rows]];
    for(const ind of [0,1,2,0,2,3])arrays.push(...point(...p[ind]),...p[ind]);
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(arrays.filter((_,i)=>i%5<3),3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(arrays.filter((_,i)=>i%5>=3),2));g.computeVertexNormals();
  append(parts,g,role,p=>{if(axis==='z')p.set(half-p.z,p.y,p.x);else if(axis==='x')p.z+=half;},
    n=>{if(axis==='z')n.set(-n.z,n.y,n.x);});g.dispose();
}

function textile(parts,item,half,high,seed){
  const h=item.height,f=item.form,variant=item.variant??0;
  if(f==='tentCorner'||f==='tentRake')roundTimber(parts,.061,h*.96,[half,h*.48,half],null,half,high);
  for(const axis of item.axes){
    const {beam}=rig(parts,axis,half,high,seed);
    const banner=f==='banner', curtain=f==='tentCurtain', left=variant%2===0;
    const lift=banner?item.lift:curtain&&variant>=8?.51:0;
    const height=banner?Math.max(.73,h*.63):h-lift;
    const flat=curtain||banner;
    const nominalWidth=banner?.59:curtain?.80:f==='tentRake'?1.57:1.18;
    const point=(u,v)=>{
      const sign=left?1:-1;
      const ext=nominalWidth*(flat?1:f==='tentRake'?.71+.29*(1-v)**.62:.16+.84*(1-v)**.62);
      const x=(u-.5)*ext+(flat?.042:sign*(v*.45-.12))*(banner?.55:1);
      const tears=(item.ragged?.16:.025)*Math.sin(31*u+seed*.14)*((1-v)**11);
      const y=lift+height*v+(v**6)*(flat?.12:.19)*sign*(u-.5)+tears;
      const z=(flat?.032:.34)*(1-v)*Math.sin(Math.PI*u)+.040*Math.sin(u*11+v*2)*((1-v)**1.2)+.006;
      return [x,y,z];
    };
    shapePatch(parts,'fabric',high?14:6,high?13:6,point,axis,half);
    if(banner||curtain||f==='tentRake'){
      const L=point(0,1),R=point(1,1);
      beam(L,R,banner?.056:.034,.040,'wood',true);
    }
    if(variant<=2||variant===6||variant===7){
      const [x]=point(left?1:0,1);
      beam([x,lift,0],[x,h,0],.049,.049,'wood',true);
    }
    for(let i=0;i<(high?8:4);i++){
      const v=(i+1)/(high?10:6),p=point(left?0:1,v);
      beam(p,[p[0]+(left?-.039:.039),p[1]-.013,p[2]],.013,.015,'rope',true);
    }
  }
}

function woodWall(parts,item,half,high,seed){
  const h=item.height,f=item.form;
  if(f==='fortified'&&!item.axes.length){
    const body={...item,height:h*.80,courses:Math.max(2,item.courses-1),depth:item.depth*1.17};
    joinPier(parts,body,half,high,seed,false);
    const {beam}=helpers(parts,high,seed);
    for(const x of [-.08,0,.08])beam([half+x,h*.76,half],[half+x,h-Math.abs(x)*.8,half],.039,'metal');
    return;
  }
  for(const axis of item.axes){
    const {block,beam,sheet}=rig(parts,axis,half,high,seed);
    if(f==='leatherDoor'){
      const width=1.04, r=width*.50;
      if(!item.open){
        const outline=[P(-r,0),P(r,.026),P(r,h-.03),P(-r,h)];
        sheet(outline,[],.067,'leather');
        beam([-r,0,.01],[-r,h,.01],.079,.063,'wood',true);
        beam([r,.017,.01],[r,h-.04,.01],.071,.063,'wood',true);
      }else{
        for(const x of [-r,r])beam([x,0,0],[x,h,0],.076,.067,'wood',true);
        shapePatch(parts,'leather',high?10:4,10,(u,v)=>{
          const reach=.19+(1-v)**1.7*.63;
          return [-r+u*reach,v*h,.02+.18*Math.sin(Math.PI*u)*(1-v)];
        },axis,half);
      }
      continue;
    }
    if(f==='palisade'||f==='fortified'){
      if(f==='fortified'&&!item.gate){
        block(-half,half,0,h*.72,item.depth,'stone');
        for(let i=0;i<item.bars;i++){
          const x=lerp(-half+.07,half-.07,i/(item.bars-1));
          beam([x,h*.62,0],[x,h,0],.042,.042,'metal');
        }
        for(const y of [h*.84,h*.92])beam([-half,y,0],[half,y,0],.033,.034,'metal');
      }else{
        const count=f==='palisade'?(item.lean?4:5):item.bars;
        const step=1.16/count;
        for(let j=0;j<count;j++){
          const x=-half+step*(j+.5),length=h*(.9+(j%3)*.051);
          const tip=[x+(item.lean?-.25:0),length,item.lean?-.08:0];
          const shaft=[tip[0],length-(item.pointed?.16:0),tip[2]];
          const size=f==='fortified'?.043:step*.925;
          beam([x,0,0],shaft,size,size,f==='fortified'?'metal':'wood',true);
          if(item.pointed){
            const p=V(...shaft),q=V(...tip),delta=q.clone().sub(p);
            const cone=new THREE.ConeGeometry(size*.47,delta.length(),high?9:6).toNonIndexed();
            cone.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0,1,0),delta.normalize()));
            cone.translate(...p.lerp(q,.5));
            append(parts,cone,'cut',v=>{if(axis==='z')v.set(half-v.z,v.y,v.x);else v.z+=half;},
              n=>{if(axis==='z')n.set(-n.z,n.y,n.x);});cone.dispose();
          }
        }
        if(item.head)block(-.43,-.28,h-.34,h-.158,.173,'bone');
      }
      continue;
    }
    const bamboo=f==='bambooPanel';
    const count=bamboo?Math.round(15+(item.variant??0)%3):6;
    const bend=bamboo && [0,3,5,7,8].includes(item.variant);
    const span=bamboo&&[4,6,9,10].includes(item.variant)?.60:1.16;
    const step=span/count;
    for(let i=0;i<count;i++){
      const x=(i+.5)*step-span/2;
      if(bamboo){
        const z=bend?Math.pow(x/span,2)*.41:0;
        beam([x,0,z],[x,h-(i%3)*.034,z],.061,.054,'wood',true);
      }else block(x-step*.49,x+step*.49,0,h-(i%3)*.005,item.depth,'wood');
    }
    if(item.rails||bamboo){
      const ys=bamboo?[h*.17,h*.82]:[.09,h-.12];
      for(const y of ys)beam([-span/2,y,.064],[span/2,y,.064],bamboo?.035:.103,.041,bamboo?'rope':'oak');
    }
    if(f==='secret')block(-.016,.012,0,h,.141,'interior',.011);
  }
}

function natural(parts,item,half,high,seed){
  const H=helpers(parts,high,seed),f=item.form,h=item.height;
  if(f==='terrain'||f==='tile'||f==='grate'){
    if(f==='grate'){
      for(const axis of [0,1])for(let j=0;j<6;j++){
        const x=-half+j*1.16/5;
        H.box(axis?[1.16,.072,.044]:[.044,.072,1.16],axis?[0,.034,x]:[x,.034,0],'metal',.005);
      }
    }else{
      H.box([1.16,f==='tile'?.064:.10,1.16],[0,.036,0],f==='tile'?'metal':'soil',.003);
      if(f==='terrain')for(let i=0;i<(high?13:5);i++){
        const x=((seed*7+i*43)%101-50)/100,z=((seed*23+i*59)%99-49)/100;
        H.rubble([x,.086,z],[.021+(i%4)*.013,.019+(i%3)*.011,.028+(i%5)*.013],i,'soil');
      }
    }
    return;
  }
  if(f==='ruin'){
    const corner=item.axes.length>1;
    const cap=item.height;
    for(const axis of item.axes.length?item.axes:['x']){
      const {block}=rig(parts,axis,half,high,seed);
      const rows=Math.max(1,item.courses);
      for(let j=0;j<rows;j++){
        const y0=cap*j/rows;
        const count=j===rows-1?2:3;
        for(let i=0;i<count;i++){
          const x=lerp(-half,.53,(i+.5)/count);
          const depth=corner?.326:item.depth;
          const y1=y0+cap/rows*(j===rows-1?.59+((seed+i*7)%6)*.075:.94);
          block(x-.53/count,x+.53/count,y0+.011,y1,depth*(.87+((seed+i)%4)*.04),'stone',
            i%2?.018:-.009,true);
        }
      }
    }
    return;
  }
  if(seed===0x0271){
    for(const axis of ['x','z']) for(let i=0;i<4;i++){
      const pos=lerp(-half+.049,half-.034,i/3);
      H.rubble(axis==='x'?[pos,.105+(i%2)*.024,half]:[half,.105+(i%2)*.024,pos],
        [.127,.104,.127],i,'stone');
    }
    return;
  }
  if(f==='caveCurve'||f==='caveLintel'||f==='fragment'){
    const profile=item.profile.slice().reverse(), low=item.lift, radius=item.depth*.5;
    const segment=high?10:6, vertices=[],normalUv=[];
    const rings=[];
    for(const [i,[left,right]] of profile.entries()){
      const y=low+i/Math.max(1,profile.length-1)*h, mid=(left+right)/2, width=Math.max(.038,(right-left)*.48);
      rings.push(Array.from({length:segment},(_,j)=>{
        const a=j*2*Math.PI/segment;
        const jitter=1+.074*Math.sin(seed+i*2.1+j*1.7);
        const side=mid+Math.cos(a)*width*jitter;
        const dep=Math.sin(a)*radius*jitter;
        return [Math.SQRT1_2*(side+dep),y+.024*Math.sin(j*1.7+i),Math.SQRT1_2*(dep-side)];
      }));
    }
    for(let i=0;i<rings.length-1;i++)for(let j=0;j<segment;j++){
      const v=[rings[i][j],rings[i+1][j],rings[i+1][(j+1)%segment],rings[i][(j+1)%segment]];
      for(const a of [0,1,2,0,2,3]){
        vertices.push(...v[a]);normalUv.push((j+(a>=2?1:0))/segment,(i+(a===1||a===2?1:0))/(rings.length-1));
      }
    }
    for(const i of [0,rings.length-1]){
      const v=rings[i],p=v.reduce((s,a)=>s.add(V(...a)),V(0,0,0)).divideScalar(v.length);
      for(let j=0;j<segment;j++){
        const k=(j+1)%segment;
        vertices.push(...p,...v[i===0?j:k],...v[i===0?k:j]);
        normalUv.push(.5,.5,.4,.3,.6,.3);
      }
    }
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));
    g.setAttribute('uv',new THREE.Float32BufferAttribute(normalUv,2));g.computeVertexNormals();
    append(parts,g,'stone');g.dispose();
  }
}

function stair(parts,item,high,seed){
  const h=helpers(parts,high,seed),t=item.turn??0;
  const angle=t*Math.PI/2,cs=Math.cos(angle),sn=Math.sin(angle);
  const baseH=item.height, levels=3, half=.58;
  if(item.style==='arc'){
    const segments=high?16:9;
    for(let row=0;row<levels;row++){
      const y0=baseH*row/levels,y1=baseH*(row+1)/levels;
      const radius=half*(1-(row/(levels+1))*.81);
      const region=[P(0,0),...Array.from({length:segments+1},(_,i)=>P(radius*Math.cos(i*Math.PI/2/segments),radius*Math.sin(i*Math.PI/2/segments)))];
      const shape=new THREE.Shape(region);
      const g=new THREE.ExtrudeGeometry(shape,{depth:y1-y0,bevelEnabled:false});
      g.rotateX(-Math.PI/2).rotateY(angle);g.translate(0,y0,0);
      append(parts,g,row===levels-1&&item.carpet?'carpet':'stone');g.dispose();
    }
  }else{
    for(let row=0;row<levels;row++){
      const frac=row/levels,step=baseH/levels;
      const a=item.style==='corner'?1.16*(1-frac*.60):1.155;
      const depth=1.16*(1-frac*.65),focus=(1.16-depth)*.5;
      const fx=item.style==='corner'?focus*.79:0;
      const offsets=[fx*cs+focus*sn,baseH*row/levels+step*.50,-fx*sn+focus*cs];
      const g=high?new RoundedBoxGeometry(a,step,depth,1,.024):new THREE.BoxGeometry(a,step,depth).toNonIndexed();
      g.rotateY(angle);
      h.place(g,'stone',offsets);
      if(item.carpet){
        const rug=new THREE.BoxGeometry(a*.90,.016,depth*.91).toNonIndexed().rotateY(angle);
        h.place(rug,'carpet',[offsets[0],offsets[1]+step*.51,offsets[2]]);
      }
    }
  }
}

function prop(parts,item,half,high,seed){
  const H=helpers(parts,high,seed),f=item.form;
  const [px,py]=item.sourceSpan;
  const w=THREE.MathUtils.clamp(px*.027,.13,1.58);
  const life=THREE.MathUtils.clamp(py*.026,.13,1.88);
  const S=item.shift??0;
  const offset=(Math.abs(S)<=1.1?S:Math.sign(S)*1.1)*.69;
  const lift=item.lift>1.5?item.lift:.03;
  const place=(x,y,z)=>[x+offset*Math.SQRT1_2,y+lift,z-offset*Math.SQRT1_2];
  const box=(s,c,role,r)=>H.box(s,place(...c),role,r);
  const ball=(c,s,role,shape)=>H.ellipsoid(place(...c),s,role,shape);
  const beam=(a,b,width,role,round)=>H.beam(place(...a),place(...b),width,role,round);
  if(['gem','crystal','heart','spark'].includes(f)){
    if(f==='heart'){
      ball([-.08,.21,0],[.13,.125,.113],'gem');ball([.08,.21,0],[.13,.125,.113],'gem');
      H.place(new THREE.CylinderGeometry(.18,.026,.22,high?7:5,1).toNonIndexed(),'gem',place(0,.116,0));
      return;
    }
    const count=f==='crystal'?(high?7:5):f==='spark'?(high?10:6):1;
    if(f==='crystal')H.rubble(place(0,.1,0),[.46,.13,.35],0,'stone');
    for(let i=0;i<count;i++){
      const angle=i*2.399,spread=f==='crystal'?.35:f==='spark'?.073:0;
      const height=f==='crystal'?(i===0?1.45:.50+i%4*.16):f==='spark'?.049+((i+seed)%3)*.024:life*.59;
      const radius=f==='crystal'?.11+i%3*.022:f==='spark'?.014:w*.38;
      const shape=new THREE.CylinderGeometry(0,radius,height*.48,high?(f==='gem'?8:6):5,1).toNonIndexed();
      const base=new THREE.CylinderGeometry(radius,radius*.58,height*.62,high?7:5,1).toNonIndexed();
      const x=Math.cos(angle)*spread,z=Math.sin(angle)*spread;
      const lean=new THREE.Quaternion().setFromAxisAngle(V(Math.sin(angle),0,-Math.cos(angle)),f==='crystal'&&i?.26:0);
      H.place(base,'gem',place(x,height*.29,z),lean);
      H.place(shape,'gem',place(x,height*.80,z),lean);
    }
    return;
  }
  if(f==='skull'||f==='standard'){
    const y=f==='standard'?item.height-.29:.22;
    const width=f==='standard'?.17:.21;
    ball([0,y,0],[width,.176,.158],'bone');
    ball([0,y-.146,.031],[width*.63,.054,.103],'bone');
    for(const x of [-.073,.073])ball([x,y-.029,.129],[width*.25,.049,.045],'interior');
    for(let i=0;i<5;i++)box([.022,.040,.028],[(i-2)*.026,y-.117,.114],'bone');
    if(f==='standard'){
      beam([-.12,0,-.045],[-.12,item.height+.13,-.045],.053,'wood');
      beam([.07,.4,-.14],[-.19,item.height+.02,.077],.042,'wood');
      const shield=new THREE.CylinderGeometry(.26,.24,.08,high?14:8).toNonIndexed().rotateX(Math.PI*.44).rotateZ(item.turn?.25:-.25);
      H.place(shield,'oak',place(.17,item.height*.42,.066));
      for(let i=0;i<5;i++)box([.045,.045,.04],[.04+i*.06,item.height*.42,.13],'metal');
    }
    return;
  }
  if(f==='cart'){
    const sign=item.turn?1:-1;
    box([.80,.073,.94],[0,.24,0],'oak');
    for(const x of [-.41,.41])box([.067,.286,.95],[x,.40,0],'wood');
    for(const z of [-.47,.47])box([.82,.28,.060],[0,.40,z],'wood');
    for(const x of [-.48,.48]){
      const wheel=new THREE.TorusGeometry(.285,.038,high?8:5,high?24:12).rotateY(Math.PI*.5);
      H.place(wheel.toNonIndexed(),'oak',place(x,.29,0));wheel.dispose();
      for(let k=0;k<(high?8:5);k++){
        const a=k*Math.PI/(high?4:2.5);
        beam([x,.29,0],[x,.29+Math.sin(a)*.263,Math.cos(a)*.263],.033,'wood',false);
      }
    }
    for(const x of [-.26,.26])beam([x,.30,sign*.46],[x,.18,sign*.86],.059,'oak',false);
    if(item.loaded)for(let i=0;i<7;i++)ball([(i*13%7-3)*.087,.53+(i%3)*.032,(i*9%5-2)*.106],
      [.10,.075,.089],i%3===0?'green':i%3===1?'yellow':'debris','facet');
    return;
  }
  if(f==='trapdoor'||f==='ladder'){
    if(f==='trapdoor'&&item.opened)box([1.16,.035,1.16],[0,.008,0],'interior',0);
    for(let i=0;i<(f==='ladder'?6:7);i++){
      const k=(i-3)*.146;
      const dx=item.turn%2===0?0:k,dz=item.turn%2===0?k:0;
      const c=item.turn%2===0?[.95,.064,f==='ladder'?.067:.139]:[f==='ladder'?.067:.139,.064,.95];
      if(!item.opened)box(c,[dx,.045,dz],'wood');
      else box([.95,.137,.067],[0,.09+i*.135,.43],'wood');
    }
    for(const x of [-.47,.47])box([.055,.10,1.055],[x,.042,0],'oak');
    if(f==='trapdoor')for(const x of [-.35,.35])box([.076,.029,.22],[x,.088,-.40],'metal');
    return;
  }
  if(f==='rope'||f==='ropeCoil'){
    const curve=[];
    for(let n=0;n<=38;n++){
      const t=n/38;
      if(f==='ropeCoil'){
        const a=t*Math.PI*8;
        curve.push(V(...place(Math.cos(a)*(.114+t*.13),.08+t*.09,Math.sin(a)*(.11+t*.10))));
      }else curve.push(V(...place(item.axes[0]==='x'?t-.5:0,.13+.092*Math.sin(Math.PI*t),item.axes[0]==='z'?t-.5:0)));
    }
    const mesh=new THREE.TubeGeometry(new THREE.CatmullRomCurve3(curve),high?40:17,.024,high?7:5,false);
    append(parts,mesh.toNonIndexed(),'rope');mesh.dispose();
    return;
  }
  if(f==='sack'){
    ball([-.05,life*.30,0],[w*.43,life*.37,w*.30],'leather');
    ball([w*.22,life*.28,.01],[w*.16,life*.14,w*.15],'rope','facet');
  }else if(f==='cotton'){
    for(let i=0;i<(high?6:4);i++){
      const x=(i*.113% .35)-.17,z=(i*.13% .31)-.16;
      beam([0,.02,0],[x,.4+(i%3)*.12,z],.023,'green');
      ball([x,.46+(i%3)*.12,z],[.078,.073,.069],'bone');
    }
  }else if(f==='lamp'){
    ball([-.053,.10,0],[.23,.067,.148],'metal');
    ball([-.13,.143,0],[.114,.073,.104],'metal');
    beam([.11,.106,0],[.23,.135,0],.065,'metal');
  }else if(f==='scroll'){
    box([.66,.033,.47],[0,.054,0],'paper',.009);
    for(const x of [-.33,.33])beam([x,.066,-.28],[x,.066,.28],.071,'oak');
    for(let i=0;i<5;i++)box([.30,.003,.009],[-.039,.074,(i-2)*.059],'interior',0);
  }else if(f==='tusk'){
    for(let i=0;i<9;i++){
      const a=i/9,b=(i+1)/9;
      beam([a*.64-.32,.07+a*a*.35,0],[b*.64-.32,.07+b*b*.35,0],.099*(1-a*.89),'bone');
    }
  }else if(f==='bollard'||f==='pole'){
    const len=item.height;
    const diameter=f==='bollard'?.52:item.heightZ>=20?.079:.184;
    const pole=new THREE.CylinderGeometry(diameter*.49,diameter*.54,len,high?14:8);
    H.place(pole.toNonIndexed(),'wood',place(0,len*.5,0));pole.dispose();
    if(f==='bollard'){
      H.place(new THREE.CylinderGeometry(diameter*.48,diameter*.48,.011,high?18:9).toNonIndexed(),'cut',place(0,len,0));
      if(item.ropes)for(let j=0;j<3;j++){
        const ring=new THREE.TorusGeometry(diameter*.503,.021,high?8:5,high?22:12).rotateX(Math.PI*.5);
        H.place(ring.toNonIndexed(),'rope',place(0,len*.60+j*.052,0));ring.dispose();
      }
      if(item.wet)ball([0,.017,0],[.39,.019,.34],'water');
    }
  }else if(f==='console'){
    box([.76,.84,.79],[0,.414,0],'metal',.017);
    const sign=item.turn?-1:1, angle=-.87*sign;
    H.place(new THREE.BoxGeometry(.74,.64,.093).toNonIndexed().rotateX(angle),'metal',place(0,.92,sign*.101));
    H.place(new THREE.BoxGeometry(.624,.488,.028).toNonIndexed().rotateX(angle),'interior',place(0,.965,sign*.151));
    for(let i=0;i<6;i++){
      const t=i*.054-.118;
      const bar=new THREE.BoxGeometry(.255-(i%3)*.035,.017,.014).toNonIndexed().rotateX(angle);
      H.place(bar,i%3===0?'red':i%3===1?'yellow':'green',place(-.105,.988+t*.65,sign*(.157-t*.76)));
    }
    ball([.196,.956,sign*.206],[.051,.045,.038],'green');
  }else if(f==='horseArmor'){
    ball([-.27,.39,0],[.73,.37,.39],'metal');
    ball([.45,.77,-.02],[.28,.45,.27],'metal');
    ball([.76,.95,-.02],[.33,.19,.19],'metal');
    ball([.96,.83,-.02],[.19,.10,.138],'metal');
    for(const z of [-.11,.10]){
      beam([.61,.97,z],[.48,1.24,z],.09,'metal');
      ball([.81,.97,z],[.055,.052,.045],'interior');
    }
    for(let i=0;i<4;i++)for(const sign of [-1,1])box([.29,.21,.075],[-.70+i*.26,.31,sign*.335],'metal');
  }else if(f==='dagges'){
    const length=THREE.MathUtils.clamp(w,.36,.71);
    const axis=item.axes[0];
    const y=item.lift+.09;
    const g=rig(parts,axis,0,high,seed);
    g.beam([-length/2,y,0],[length/2,y,0],.045,.041,'metal');
    if(item.teeth)for(let i=0;i<4;i++){
      const x=-length/2+i*length/4;
      g.sheet([P(x,y),P(x+length/5,y),P(x+length/10,y-.15)],[],.033,'metal');
    }
  }
}

function architecture(parts,item,half,high,seed){
  const d=item.depth,h=item.height;
  if(item.form==='painting'){
    const {block,sheet}=rig(parts,item.axes[0],half,high,seed);
    const w=Math.min(.91,item.sourceSpan[0]*.032),oy=item.lift+.10,top=oy+item.height;
    const inlay=rect(-w/2+.042,w/2-.042,oy+.043,top-.042);
    const frame=rect(-w/2,w/2,oy,top);
    if(item.damaged)inlay[2].add(P(-.033,-.069));
    sheet(frame,[inlay],.072,'oak');
    sheet(inlay,[],.033,'art');
    for(const y of [oy+.013,top-.014])block(-w/2,w/2,y-.014,y+.014,.096,'dressing');
    return;
  }
  if(item.form==='metalPanel'){
    if(item.controls)for(const axis of item.axes){
      if(axis==='z')panel(parts,item,half,high,seed);
      else {
        const copy=Object.fromEntries(roles.map(role=>[role,{position:[],normal:[],uv:[]}]));
        panel(copy,item,half,high,seed);
        for(const [role,data] of Object.entries(copy)){
          for(let i=0;i<data.position.length;i+=3){
            const x=data.position[i],z=data.position[i+2],nx=data.normal[i],nz=data.normal[i+2];
            parts[role].position.push(z,data.position[i+1],2*half-x);
            parts[role].normal.push(nz,data.normal[i+1],-nx);
          }
          parts[role].uv.push(...data.uv);
        }
      }
    }else for(const axis of item.axes){
      const {block,sheet}=rig(parts,axis,half,high,seed),span=item.skinny?.20:1.16;
      block(-span/2,span/2,0,h,d,'metal');
      for(const y of [.12,h-.13,h*.61])block(-span/2,span/2,y-.041,y+.041,d+.026,'metal');
      if(item.circle){
        for(const z of [-1,1]){
          const edge=Array.from({length:high?18:10},(_,i)=>P(.275*Math.cos(i*2*Math.PI/(high?18:10)),h*.69+.32*Math.sin(i*2*Math.PI/(high?18:10))));
          sheet(edge,[],.034,'metal',z*(d*.51));
          for(const x of [-.26,.26])block(x-.028,x+.028,.19,h*.64,d+.042,'metal');
        }
      }
    }
    return;
  }

  if(item.family==='marble'||item.family==='plaster'||item.smooth){
    const smooth=item.family==='marble'||item.family==='plaster'?item:{...item,family:'marble',mold:0};
    if(item.form==='archWindow'){
      for(const axis of item.axes)moldedBay(parts,{...smooth,family:'marble',form:'window',mold:0},axis,half,high,seed);
    }else smoothStructure(parts,smooth,half,high,seed);
  }else if(item.form==='corner')buildCorner(parts,item,half,high,seed);
  else if(item.form==='pier')joinPier(parts,item,half,high,seed,false);
  else if(item.form==='fort'||item.form==='fortCorner'||item.form==='fortEnd')
    towerPart(parts,{...item,form:item.form==='fortEnd'?'fortLeg':'fort'},half,high,seed);
  else if(item.form==='slope'||item.form==='buttress')shapedPanel(parts,item,half,high,seed);
  else if(item.form==='archCap'){
    for(const axis of item.axes){
      const {block}=rig(parts,axis,half,high,seed);
      block(-half,half,item.minY,item.minY+.355,d,'stone');
    }
  }else{
    if(item.form==='archCorner')joinPier(parts,item,half,high,seed,false);
    for(const axis of item.axes){
      if(item.form.startsWith('arch'))archSegment(parts,item,axis,half,high,seed);
      else if(item.form==='window'||item.form==='ruinWindow')windowBay(parts,
        item.opening?item:{...item,opening:.36,sill:.82,spring:1.45,crown:1.75},axis,half,high,seed);
      else ordinaryBay(parts,item,axis,half,high,seed);
    }
  }
  if(item.quoin){
    if(item.form==='corner') {
      for(let i=0;i<7;i++){
        const width=i%2?.318:.218,depth=i%2?.220:.318;
        addBlock(parts,[width,h/7-.013,depth],V(half-.047,h*(i+.5)/7,half-.050),'quoin',null,half,high,seed+i);
      }
      return;
    }
    for(const axis of item.axes){
      const {block}=rig(parts,axis,half,high,seed);
      const rows=7;
      for(let i=0;i<rows;i++){
        const end=item.quoin>0?half:-half,right=item.quoin>0,w=i%2?.23:.155;
        block(right?end-w:end,right?end:end+w,h*i/rows+.008,h*(i+1)/rows-.008,d+.085,'quoin');
      }
    }
  }
  if(item.engrave||item.interface){
    for(const axis of item.axes){
      const {block}=rig(parts,axis,half,high,seed);
      block(-half+.009,half-(item.form==='corner'?d*.36:0),h*.68,h*.86,d+.039,item.engrave?'frieze':'dressing');
    }
    if(item.form==='pier')addBlock(parts,[d+.039,h*.18,d+.039],V(half,h*.77,half),
      item.engrave?'frieze':'dressing',null,half,high,seed);
  }
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue='',geometryOnly=false}={}){
  const design=await spec,item=design.items[graphic];
  if(!item||!['high','low'].includes(lod)||!['new','aged'].includes(condition))throw new Error('无效的构件或材质。');
  const high=lod==='high',half=design.tileM*.5,seed=Number.parseInt(graphic,16),form=item.form;
  const parts=Object.fromEntries(roles.map(role=>[role,{position:[],normal:[],uv:[]}]));
  if(form.startsWith('tent')||form==='banner')textile(parts,item,half,high,seed);
  else if(['palisade','plankFence','bambooPanel','leatherDoor','fortified'].includes(form)||
      (item.family==='timber'&&['bay','secret'].includes(form)))woodWall(parts,item,half,high,seed);
  else if(form==='stair')stair(parts,item,high,seed);
  else if(form==='caveEntrance')cave(parts,item,high,seed);
  else if(['caveCurve','caveLintel','fragment','ruin','terrain','tile','grate'].includes(form))natural(parts,item,half,high,seed);
  else if(['gem','crystal','heart','spark','skull','standard','cart','trapdoor','ladder','rope','ropeCoil','sack','cotton',
    'lamp','scroll','tusk','bollard','pole','console','horseArmor','dagges'].includes(form))prop(parts,item,half,high,seed);
  else architecture(parts,item,half,high,seed);
  const meshes=await Promise.all(Object.entries(parts).filter(([,data])=>data.position.length).map(async([role,data])=>{
    const g=new THREE.BufferGeometry();
    for(const [key,values] of Object.entries(data))g.setAttribute(key,new THREE.Float32BufferAttribute(values,key==='uv'?2:3));
    if(form==='secret'||item.family==='metal'&&item.skinny||item.family==='block'&&form==='fortEnd'){
      const shift=THREE.MathUtils.clamp(item.shift,-1.6,1.6)*.42;
      g.translate(shift,0,-shift);
    }
    const mesh=new THREE.Mesh(g,await material(item,role,lod,condition,bare,geometryOnly));mesh.name=role;
    return mesh;
  }));
  const model=new THREE.Group();
  model.name=`0x${graphic} · ${item.name}`;
  model.add(...meshes);
  model.userData={graphic,lod,condition,hue:hue||null,version:design.version,pivotM:[0,0,0],heightZ:item.heightZ,
    collisionHeightM:item.heightZ*design.zUnitM,designHeightM:item.height,form,axes:item.axes};
  if(!bare&&hue){
    const previous=meshes.map(mesh=>mesh.material);
    for(const family of ['stone','wood','detail']) {
      for(const mesh of meshes)if(mesh.material.userData.atlas)applyComponentHue(mesh,family,hue);
    }
    previous.forEach((mat,i)=>{if(mat!==meshes[i].material)mat.dispose();});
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
