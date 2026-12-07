import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { append } from '../orthographic-0056-00eb/model.mjs';

export const output=new URL('../../../art/item/042c-0651-orthographic-v2/',import.meta.url);
export const spec=fetch(new URL('design.json',import.meta.url)).then(response=>response.json());
const textureLoader=new THREE.TextureLoader(), textureCache=new Map();
const vec=(x,y,z)=>new THREE.Vector3(x,y,z);
const mix=THREE.MathUtils.lerp;
const jitter=(seed,i)=>THREE.MathUtils.euclideanModulo(Math.sin(seed*2.728+i*8.311)*7245.78,1);
const fixedColors={ember:'#e77821',flame:'#ffd97e',wax:'#e9e1cd',void:'#1a1614'};
const namedColors={joints:'#403632',trim:'#d9b477',roofFrame:'#9d723c',iron:'#777879',bronze:'#a68a56',
  face:'#acaaa7',silver:'#b7b8b8',ash:'#6d5c4a',blue:'#424874',flue:'#94734f'};
const secondaryAtlases={joints:'mortar',trim:'sand',roofFrame:'oak',face:'iron',silver:'iron',ash:'cave',blue:'bluestone',flue:'sand'};
const roleUsesMetal=role=>role==='iron';
const woodSkins=new Set(['oak','shingle','beam','greenlog','greylog','frond','thatch','canvas','tattered','velvet']);

export function kit(high,seed){
  const parts={};
  let turn=0, offset=[0,0,0];
  const move=(quarter,x=0,y=0,z=0)=>{turn=quarter*Math.PI/2;offset=[x,y,z];};
  const roleData=role=>parts[role]??=( {position:[],normal:[],uv:[]} );
  const put=(geometry,role,center=[0,0,0],rotation=null)=>{
    if(rotation)geometry.applyQuaternion(rotation);
    geometry.translate(...center);
    if(turn)geometry.rotateY(turn);
    if(offset.some(Boolean))geometry.translate(...offset);
    append({[role]:roleData(role)},geometry,role);
    geometry.dispose();
  };
  const box=(w,h,d,x,y,z,role='skin',radius=.012)=>{
    if(Math.min(w,h,d)<.002)return;
    const shape=high&&radius?new RoundedBoxGeometry(w,h,d,1,Math.min(radius,w*.21,h*.21,d*.21)):
      new THREE.BoxGeometry(w,h,d).toNonIndexed();
    put(shape,role,[x,y,z]);
  };
  const ball=(x,y,z,a,b,c,role='skin',faceted=false,stable=false)=>{
    const shape=faceted?new THREE.IcosahedronGeometry(1,high&&!stable?1:0):
      new THREE.SphereGeometry(1,high&&!stable?16:12,high&&!stable?12:8).toNonIndexed();
    shape.scale(a,b,c);
    put(shape,role,[x,y,z]);
  };
  const beam=(a,b,r,role='skin',end=r,sides=0)=>{
    const start=vec(...a),delta=vec(...b).sub(start),length=delta.length();
    if(length<.003)return;
    const rotation=new THREE.Quaternion().setFromUnitVectors(vec(0,1,0),delta.normalize());
    const geometry=sides?new THREE.CylinderGeometry(end,r,length,sides).toNonIndexed():
      new THREE.BoxGeometry(r*2,length,end*2).toNonIndexed();
    put(geometry,role,start.addScaledVector(delta,length/2).toArray(),rotation);
  };
  const rod=(points,r,role='skin')=>{
    const path=new THREE.CatmullRomCurve3(points.map(p=>vec(...p)));
    const geometry=new THREE.TubeGeometry(path,high?18:8,r,high?8:6,false).toNonIndexed();
    put(geometry,role);
  };
  const poly=(points,holes,depth,role='skin')=>{
    const outline=new THREE.Shape(points.map(p=>new THREE.Vector2(...p)));
    outline.holes=holes.map(h=>new THREE.Path(h.map(p=>new THREE.Vector2(...p))));
    const geometry=new THREE.ExtrudeGeometry(outline,{steps:1,depth,bevelEnabled:false});
    geometry.translate(0,0,-depth/2);
    const positions=geometry.attributes.position;
    const uv=geometry.attributes.uv;
    for(let i=0;i<positions.count;i++)uv.setXY(i,THREE.MathUtils.euclideanModulo(positions.getX(i)/2+.5,1),
      THREE.MathUtils.euclideanModulo(positions.getY(i)/3,1));
    put(geometry,role);
  };
  const patch=(tiles,role='skin')=>{
    const positions=[],uvs=[];
    for(const tile of tiles){
      const [a,b,c,d]=tile;
      for(const [p,u,v] of [[a,0,0],[c,1,1],[b,1,0],[a,0,0],[d,0,1],[c,1,1]]){
        positions.push(...p);uvs.push(u,v);
      }
    }
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
    geometry.setAttribute('uv',new THREE.Float32BufferAttribute(uvs,2));
    geometry.computeVertexNormals();
    put(geometry,role);
  };
  return {parts,high,random:i=>jitter(seed,i),move,put,box,ball,beam,rod,poly,patch};
}

export function floor(k,item,half){
  const {box,beam,random,move,ball}=k, size=half*2;
  const type=item.layout??'flags', rowSize=type==='logs'||type==='boards'?6:type==='planks'?3:4;
  const slab=(x,z,w,d,index,role='skin',thick=.073)=>{
    box(w,thick,d,x,-thick/2+random(index)*.006,z,role,.008);
  };
  if(item.cells){
    const unit=size/8;
    for(const [x,z] of item.cells)slab(-half+(x+.5)*unit,-half+(z+.5)*unit,unit+.001,unit+.001,x+z*8);
    return;
  }
  if(type==='single'){
    slab(0,0,size,size,0);
    return;
  }
  box(size,.055,size,0,-.058,0,'joints',.002);
  if(item.form==='flatRoof'){
    const rows=4,span=size/rows;
    const accent=item.trim;
    for(let i=0;i<rows;i++){
      const cuts=[-half];
      for(let j=1;j<rows;j++)cuts.push(-half+(j+(random(i*19+j)-.5)*.44)*span);
      cuts.push(half);
      for(let j=0;j<rows;j++){
        const l=cuts[j],r=cuts[j+1],z=-half+(i+.5)*span;
        const band=accent!==null&&accent!==undefined&&[i===0,j===rows-1,i===rows-1,j===0][accent];
        box(r-l-.020,.073,span-.018,(r+l)/2,-.032+random(i*21+j)*.016,z,band?'trim':'skin',.028);
      }
    }
    return;
  }
  if(type==='logs'||type==='boards'||type==='planks'){
    if(item.axes[0]==='z')move(1);
    const width=size/rowSize;
    for(let j=0;j<rowSize;j++){
      const z=-half+(j+.5)*width;
      if(type==='logs'){
        beam([-half,-.038,z],[half,-.038,z],width*.482,'skin',width*.482,k.high?10:6);
        continue;
      }
      const seam=item.joints[j], limits=seam?[-half,-half+size*seam,half]:[-half,half];
      for(let i=0;i<limits.length-1;i++){
        const l=limits[i],r=limits[i+1];
        slab((l+r)/2,z,r-l-.022,width-.034,j*3+i,'skin',.080);
        if(type==='boards'&&k.high)for(const x of [l+.03,r-.03])ball(x,.004,z,.010,.005,.010,'iron',true,true);
      }
    }
    return;
  }
  const rows=type==='four'?2:type==='cobbles'?6:type==='flags'?3:4;
  const span=size/rows;
  for(let j=0;j<rows;j++){
    const offset=(type==='four'?0:(j%2)*.5)*span;
    for(let i=-1;i<rows;i++){
      const l=Math.max(-half,-half+i*span+offset),r=Math.min(half,-half+(i+1)*span+offset);
      if(r-l<.04)continue;
      let split=[l,r];
      if(type==='flags'&&random(i*11+j)>.64)split=[l,mix(l,r,.56),r];
      for(let p=0;p<split.length-1;p++){
        const a=split[p],b=split[p+1],z=-half+(j+.5)*span;
        if(type==='cobbles'){
          ball((a+b)/2,-.030,z,(b-a)*.56,.044,span*.57,'skin',true);
        }else slab((a+b)/2,z,b-a-.014,span-.014,i+j*7+p);
      }
    }
  }
  const edge=item.border??item.trim;
  if(edge!==null&&edge!==undefined){
    const order=item.border===undefined?[edge]:[[0,1],[1],[1,2],[0],[0,1,2,3],[2],[3,0],[3],[2,3]][edge];
    for(const side of order){
      move(side);
      box(size,.018,item.border===undefined?.26:.040,0,.008,-half+(item.border===undefined?.13:.025),'trim',.002);
    }
  }
}

export function roof(k,item,half){
  const {box,beam,patch,move,random}=k, type=item.roof;
  const top=(x,z)=>{
    const u=(x+half)/(2*half),v=(z+half)/(2*half);
    if(type==='x+')return u;
    if(type==='x-')return 1-u;
    if(type==='z+')return v;
    if(type==='z-')return 1-v;
    if(type==='ridge')return 1-Math.abs((item.turn%2===0?u:v)*2-1);
    if(type==='hipOut'||type==='quarter')return Math.min(u,v);
    if(type==='hipIn')return Math.max(u,v);
    if(type==='saddle')return Math.abs(u-v);
    if(type==='pyramid')return 1-2*Math.max(Math.abs(u-.5),Math.abs(v-.5));
    if(type==='gable')return Math.max(0,Math.min(1-2*Math.abs(u-.5),v*2));
    return 0;
  };
  const y=(x,z)=>top(x,z)*item.pitch;
  const cloth=item.skin==='canvas';
  if(['hipOut','hipIn','saddle','gable','quarter'].includes(type))move(item.turn);
  const cells=item.cells;
  const foliage=['frond','thatch'].includes(item.skin);
  const tiled=['slate','shingle','terracotta'].includes(item.skin);
  const profile=cells?8:cloth?(k.high?8:4):tiled?4:foliage?7:6;
  const step=2*half/profile;
  const smooth=cloth||cells;
  const roofRows=[], undersides=[];
  if(item.hanging){
    const height=item.spriteBox[3]-item.spriteBox[1];
    const width=item.widthPx/(22/1.16*Math.SQRT2);
    const length=Math.max(.11,height*.126/4);
    move(.5);
    const strips=k.high?14:8;
    const panels=[];
    for(let i=0;i<strips;i++){
      const left=(i/strips-.5)*width,right=((i+1)/strips-.5)*width;
      const t=i/(strips-1);
      const taper=item.widthPx>=42&&height>=45?1:1-.45*Math.abs(t-.48);
      const top=length*taper;
      const slight=random(i+31)*.028;
      const z=.011*Math.sin(i*2.18);
      panels.push([[left,slight,z],[right,slight,z],[right,top,z+.012],[left,top,z+.012]]);
      if(k.high)beam([(left+right)*.5,slight,z+.013],[(left+right)*.5,top,z+.020],.012,'skin',.006,6);
    }
    patch(panels);
    return;
  }
  if(foliage&&!cells){
    for(let i=0;i<(k.high?58:24);i++){
      const x=(random(i*7)-.5)*2*half,z=(random(i*5+4)-.5)*2*half;
      const endX=THREE.MathUtils.clamp(x+(random(i+9)-.5)*.40,-half+.014,half-.014);
      const endZ=THREE.MathUtils.clamp(z+.30,-half+.014,half-.014);
      const elev=(j)=>.019+j*.037;
      beam([x,y(x,z)+elev(random(i)),z],[endX,y(endX,endZ)+.035,endZ],k.high?.014:.021,'skin',.007,6);
    }
  }
  for(let j=0;j<profile;j++){
    for(let i=0;i<profile;i++){
      if(cells&&!cells.some(([x,z])=>x===i&&z===j))continue;
      const left=-half+i*step,right=left+step,back=-half+j*step,front=back+step;
      const dent=cloth?.033*Math.sin(i*Math.PI/profile)*Math.sin(j*Math.PI/profile):0;
      const topPoint=(x,z)=>[x,y(x,z)-dent,z];
      const lowPoint=(x,z)=>[x,y(x,z)-dent-.032,z];
      if(smooth){
        if(cells&&k.high){
          const a=mix(left,right,.27),b=mix(left,right,.76),c=mix(back,front,.18),d=mix(back,front,.84);
          beam([a,y(a,c)+.010,c],[b,y(b,d)+.019,d],.008,'skin',.005,6);
        }
        roofRows.push([topPoint(left,back),topPoint(right,back),topPoint(right,front),topPoint(left,front)]);
        undersides.push([lowPoint(left,front),lowPoint(right,front),lowPoint(right,back),lowPoint(left,back)]);
      }else{
        const x=left+step/2,z=back+step/2;
        const tileRole='skin';
        const rib=item.skin==='beam'||item.skin==='frond'||item.skin==='thatch';
        const l=left+(i?-.010:0),r=right-(i===profile-1?0:.019);
        const a=topPoint(l,z),b=topPoint(r,z);
        const rise=rib?.028:k.high?.015+random(j*profile+i)*.024:.024;
        if(item.skin==='beam'){
          beam(a.map((v,p)=>v+(p===1?.04:0)),b.map((v,p)=>v+(p===1?.04:0)),step*.46,tileRole,step*.46,k.high?9:6);
        }else if(tiled){
          const flap=(u,v)=>{
            const n=.009+.014*random(i+j*profile);
            const layer=item.skin==='terracotta'?Math.sin(Math.PI*u)*.084:item.skin==='slate'?Math.sin(Math.PI*u)*.029:.018;
            const xx=mix(l,r,u);
            const zz=mix(back,front,v);
            return [xx,y(xx,zz)+n+layer+v*.037,zz];
          };
          const folds=item.skin==='terracotta'?(k.high?5:3):2;
          for(let p=0;p<folds;p++){
            const u=p/folds,next=(p+1)/folds;
            roofRows.push([flap(u,0),flap(next,0),flap(next,1),flap(u,1)]);
          }
          if(k.high&&j===profile-1){
            beam(flap(.09,1),flap(.91,1),.010,tileRole,.014,5);
          }
        }else{
          const points=[topPoint(l,back),topPoint(r,back),topPoint(r,front),topPoint(l,front)];
          points.forEach((point,p)=>{point[1]+=rise+(p<2?.014:0);});
          roofRows.push(points);
        }
        undersides.push([lowPoint(left,front),lowPoint(right,front),lowPoint(right,back),lowPoint(left,back)]);
        if(k.high&&['frond','thatch','terracotta'].includes(item.skin)){
          const e=.027+random(i+j*profile)*.018;
          beam([x,y(x,back)+rise,back],[x-e,y(x-e,front)+rise,front],.010,'skin',.006,6);
        }
      }
    }
  }
  if(roofRows.length)patch(roofRows);
  if(undersides.length)patch(undersides,cloth?'skin':'joints');
  if(!cloth&&!cells&&!foliage){
    for(const z of [-half,half])beam([-half,y(-half,z)-.034,z],[half,y(half,z)-.034,z],.023,'roofFrame');
  }
  if(cloth){
    const rodAt=(a,b)=>beam([a[0],y(...a)+.014,a[1]],[b[0],y(...b)+.014,b[1]],.024,'roofFrame',.021,8);
    if(type==='ridge')item.turn%2===0?rodAt([0,-half],[0,half]):rodAt([-half,0],[half,0]);
    if(type==='pyramid'||type==='gable')for(const a of [[-half,-half],[half,-half],[-half,half],[half,half]])rodAt(a,[0,0]);
    if(type==='hipOut'||type==='hipIn'||type==='quarter')rodAt([-half,-half],[half,half]);
  }
}

function arch(k,item,half){
  const {box,poly,move}=k;
  const h=item.height,w=half*2,d=.196, type=item.ends;
  const slab=(left,right,bottom,top,depth,role,side=0)=>{
    box(right-left,top-bottom,depth,(left+right)/2,(bottom+top)/2,side,role,.008);
  };
  const span=(type==='post'?.18:type==='corner'?1.03:w);
  const arms=type==='corner'?[0,1]:type==='z'?[1]:[0];
  for(const arm of arms){
    const offset=type==='corner'?-.035:0;
    move(arm,type==='corner'&&arm===1?.48:0,0,type==='corner'&&arm===0?.48:0);
    const left=offset-span/2,right=offset+span/2;
    if(item.k>=10){
      slab(left,right,0,h,d,'skin');
      slab(left,right,h*.69,h,d+.028,'skin');
      continue;
    }
    const detached=item.through;
    const tip=type==='corner'?(arm===0?left:right):[1,2,6,7].includes(item.k)?left:right;
    const base=tip===left?right:left;
    const curve=[];
    const threshold=detached?h*.49:h*.66;
    for(let i=0;i<=12;i++){
      const a=i/12;
      curve.push([mix(tip,base,a),threshold+(h*.91-threshold)*Math.sqrt(1-a*a)]);
    }
    poly([[left,h],[right,h],...(tip===left?curve.reverse():curve)],[],d,'skin');
    if(!detached){
      const width=.157,start=Math.min(base,base+(tip===left?-width:width));
      for(let i=0;i<6;i++)slab(start,start+width,h*i/6,h*(i+1)/6-.003,d,'skin');
      if(item.k<5)for(const [y,height] of [[.03,.040],[.087,.060],[.72,.110]]){
        slab(start-.020,start+width+.020,h*y,h*y+height,d+.039,'skin');
      }
    }
    slab(left,right,h-.061,h,d+.047,'skin');
    slab(left,right,h-.128,h-.069,d+.027,'skin');
    if(item.k<5){
      for(const face of [-1,1]){
        for(let i=0;i<curve.length-1;i++){
          const [x,y]=curve[i], [x2,y2]=curve[i+1];
          const z=face*(d/2+.013);
          k.beam([x,y+.045,z],[x2,y2+.045,z],.024,'skin',.022);
        }
      }
    }
  }
}

export function hearth(k,item){
  const {box,move,poly,ball,random}=k;
  const h=item.oven?4.20:item.height,w=item.half?.15:item.narrow?.60:.82,d=item.half?.25:.77;
  const z=-.06,mouth=item.narrow?.33:.48,wall=.099;
  move(item.turn);
  box(w+.065,.16,d+.045,0,.08,z,'skin');
  const throat=item.oven?h*.45:h*.42;
  const base=.16, courses=Math.round(h/.237);
  for(let i=0;i<courses;i++){
    const b=base+(h-base)*i/courses,t=base+(h-base)*(i+1)/courses;
    const y=(b+t)/2,ySize=t-b-.007, overhang=(i%2)*.014;
    const shrink=h>3&&t>h*.6?.76:1;
    box(w*shrink+overhang,ySize,wall,0,y,z-d/2+wall/2,'skin',.009);
    for(const side of [-1,1])box(wall+overhang,ySize,d-wall,side*(w*shrink-wall)/2,y,z+wall/2,'skin',.009);
    if(!item.half && (b>throat||t<(item.oven?h*.205:base+.13)))box(w*shrink-wall*.6,ySize,wall,0,y,z+d/2-wall/2,'skin',.009);
  }
  if(!item.half){
    const rise=item.oven?.43:.48, sill=item.oven?h*.21:base+.04;
    const archRadius=Math.min(mouth/2,w/2-.055);
    const left=-archRadius,right=archRadius, outer=archRadius+.049;
    const outerArc=[],innerArc=[];
    for(let i=0;i<=12;i++){
      const a=i/12*Math.PI;
      outerArc.push([Math.cos(a)*outer,sill+rise*.67+Math.sin(a)*rise*.48]);
      innerArc.unshift([Math.cos(a)*archRadius,sill+rise*.67+Math.sin(a)*rise*.30]);
    }
    move(item.turn, item.turn?d/2+z:0,0,item.turn?0:d/2+z);
    poly([...outerArc,...innerArc],[],.063,'flue');
    for(const x of [left-.027,right+.027])box(.057,rise*.67,.086,x,sill+rise*.335,0,'flue');
    box(outer*2+.10,.057,.16,0,sill-.015,.028,'skin');
    if(item.active){
      for(let i=0;i<7;i++)ball((random(4+i)-.5)*mouth,sill+.03+random(i)*.06,.016-random(i+14)*.041,.034,.028,.030,'ember',true,true);
      for(let i=0;i<3;i++)ball((i-1)*.065,sill+.116+.021*((i+item.phase)%4),.027,.032,.10+.017*((i+item.phase)%3),.041,'flame',true,true);
    }
  }
}

function stairs(k,item,half){
  const {box,poly,move,high}=k;
  const h=Math.max(.50,item.height),s=half*2,n=4;
  move(item.turn);
  if(['quarter','round','inside','well'].includes(item.stair)){
    const start=item.stair==='round'?0:-Math.PI/2;
    const end=item.stair==='round'?2*Math.PI:0;
    for(let i=0;i<n;i++){
      const p=i/n, radius=half*(1-p*.78),top=h*(i+1)/n;
      const segment=[];
      for(let j=0;j<=(high?24:12);j++){
        const theta=mix(start,end,j/(high?24:12));
        segment.push([radius*Math.cos(theta),radius*Math.sin(theta)]);
      }
      if(item.stair!=='round')segment.push([0,0]);
      const shape=new THREE.Shape(segment.map(([x,z])=>new THREE.Vector2(x,z)));
      const holes=[];
      if(item.stair==='well'){
        const inner=.15;
        for(let j=0;j<=12;j++){
          const angle=mix(start,end,j/12);holes.push([Math.cos(angle)*inner,Math.sin(angle)*inner]);
        }
        holes.push([0,0]);
        if(inner<radius)shape.holes.push(new THREE.Path(holes.map(v=>new THREE.Vector2(...v))));
      }
      const geo=new THREE.ExtrudeGeometry(shape,{depth:top,bevelEnabled:false});
      geo.rotateX(-Math.PI/2);
      const uv=geo.attributes.uv;
      for(let j=0;j<uv.count;j++)uv.setXY(j,uv.getX(j)*.7+.5,uv.getY(j)*.7+.5);
      k.put(geo,'skin');
    }
  }else{
    for(let i=0;i<n;i++){
      const tread=s/n,step=h/n;
      box(s,step*(i+1),tread+.002,0,step*(i+1)/2,half-(i+.5)*tread,'skin',.010);
    }
    if(item.stair==='side'){
      for(let i=0;i<5;i++){
        const width=.29,level=(i+.5)*s/5-half;
        const height=h*.58+i*.089;
        const side=item.k%2?1:-1;
        for(let course=0;course<3;course++){
          const row=height/3;
          box(width+((course+i)%2)*.032,row-.007,s/5-.015,side*(half-width/2),(course+.5)*row,level,'ash',.024);
        }
      }
    }
  }
}

export function adornment(k,item){
  const {box,ball,beam,rod,move,poly,high,random}=k;
  const h=Math.max(.23,item.height);
  const turn=item.k%2||0;
  const ring=(x,y,z,r,section,role='skin')=>{
    const geo=new THREE.TorusGeometry(r,section,high?9:6,high?24:12).toNonIndexed();
    geo.rotateX(Math.PI/2);k.put(geo,role,[x,y,z]);
  };
  const post=(x,z,b,t,r1,r2,role='skin')=>beam([x,b,z],[x,t,z],r1,role,r2,high?14:10);
  if(item.form==='bench'){
    move(turn);
    const width=.94,deck=.17;
    box(width,deck,.50,0,.39,0,'skin',.030);
    for(const x of [-.34,.34]){
      box(.144,.32,.362,x,.17,0,'skin',.012);
      box(.23,.070,.434,x,.046,0,'skin',.008);
    }
    return;
  }
  if(item.form==='safe'){
    move(turn);
    const s=.79,base=.07;
    box(s,s,s,0,s/2+base,0,'skin',.034);
    box(.68,.64,.037,0,.466,.405,'face');
    for(const edge of [-.355,.355]){
      box(.036,.026,.72,edge,s+base,0,'bronze',.004);
      box(.72,.026,.036,0,s+base,edge,'bronze',.004);
      box(.041,.70,.046,edge,.47,-.365,'bronze',.004);
    }
    for(const y of [.131,.793])box(.73,.038,.047,0,y,.418,'bronze');
    for(const x of [-.35,.35])box(.039,.67,.047,x,.463,.418,'bronze');
    for(const y of [.234,.695])box(.078,.088,.091,-.318,y,.417,'bronze');
    const g=new THREE.TorusGeometry(.088,.018,high?9:6,high?24:12).toNonIndexed();
    k.put(g,'bronze',[.132,.46,.457]);
    box(.018,.037,.036,-.015,.414,.440,'void');
    return;
  }
  if(item.form==='banner'){
    move(turn,item.k===0||item.k===1?.14:0,0,item.k===2||item.k===3?.13:0);
    const w=item.skin==='velvet'?.42:.61, t=item.visualHeight??2.12;
    const sig=item.k>=2&&item.k<=3?-1:1;
    const points=[[-w*.55,t*.94],[w*.55,t*.94],[w*.40,t*.12],[w*.18,t*.19],
      [w*.05,t*.073],[-w*.26,t*.15],[-w*.52,t*.05]];
    if(item.skin==='velvet')points.splice(3,4,[.15,t*.16],[-.10,t*.10],[-.13,t*.46],[-w*.60,t*.60]);
    const holes=item.skin==='tattered'?[[[-.13,t*.33],[.065,t*.50],[.01,t*.29]],[[.13,t*.62],[.22,t*.75],[.20,t*.56]]]:[];
    poly(points,holes,.033);
    if(item.skin==='tattered')for(const x of [-.16,.16])beam([x,t*.90,.012],[x*-.75,t*.22,.016],.023,'ash',.019);
    beam([-w*.69,t*.98,.025],[w*.69,t*.98,.025],.028,'roofFrame',.028,8);
    if(item.skin==='velvet')beam([sig*.13,t*.11,0],[sig*.13,t,0],.022,'bronze',.022,8);
    if(high){
      const hem=[[-w*.55,t*.94,.017],[-w*.535,t*.69,.017],[-w*.54,t*.41,.016],[-w*.52,t*.071,.014]];
      rod(hem,.009,'skin');
    }
    return;
  }
  if(item.form==='stakeFence'){
    move(turn);
    const length=item.height||2.12;
    for(let i=0;i<6;i++){
      const x=(i-2.5)*.152, tip=length-.056*random(i), st=.073;
      post(x,0,0,tip-.20,st,st);
      post(x,0,tip-.20,tip,st,.008,'trim');
    }
    for(const y of [.27,length*.77])box(.94,.093,.10,0,y,-.058,'roofFrame');
    return;
  }
  if(item.form==='rod'){
    move(turn);
    beam([-.49,.022,0],[.49,.022,0],.026,'skin',.026,k.high?12:8);
    for(const x of [-.49,.49])ball(x,.022,0,.035,.036,.036,'bronze',true,true);
    return;
  }
  if(item.form==='cat'){
    move(turn?3:1);
    ball(.015,.179,-.01,.148,.111,.311,'skin');
    ball(.00,.258,.285,.090,.104,.091,'skin',true);
    for(const x of [-.046,.047])beam([x,.309,.280],[x*1.2,.410,.286],.037,'skin',.003,6);
    for(const x of [-.082,.082])for(const z of [-.20,.186]){
      rod([[x,.17,z],[x*1.36,.086,z+.017],[x*1.38,.023,z+.066]],.037,'skin');
      ball(x*1.38,.022,z+.082,.047,.023,.060,'skin',true,true);
    }
    rod([[0,.191,-.278],[-.095,.252,-.44],[-.19,.38,-.49],[-.065,.423,-.52]],.029,'skin');
    return;
  }
  if(item.form==='candelabra'){
    move(turn);
    const length=1.94;
    post(0,0,.005,.060,.205,.165);
    post(0,0,.060,.145,.135,.057);
    post(0,0,.135,length,.039,.027);
    for(const [x,z] of [[-.32,0],[.32,0],[0,-.25],[0,.25],[0,0]]){
      const y=x||z?length-.34:length;
      if(x||z)rod([[0,y-.23,0],[x*.76,y-.14,z*.76],[x,y,z]],.022);
      post(x,z,y-.016,y+.038,.074,.058);
      post(x,z,y+.038,y+.240,.030,.022,'wax');
      ball(x,y+.238,z,.024,.011,.024,'wax',true,true);
      post(x,z,y+.232,y+.253,.006,.004,'void');
    }
    return;
  }
  if(item.form==='lamp'){
    if(!item.k){
      ball(0,.42,0,.20,.29,.15,'flame');
      for(const i of [0,1,2])ring(0,.28+i*.14,0,.171,.017,'skin');
      post(0,0,.05,.23,.095,.05);
      post(0,0,.65,.778,.065,.02);
    }else{
      ball(0,.25,0,.116,.142,.102,'flame');
      post(0,0,.35,.63,.023,.018);
      for(const x of [-.28,.28]){
        const s=Math.sign(x);
        k.move(x<0?2:0);
        poly([[0,.56],[.13,.78],[.30,.64],[.22,.64],[.20,.55],[.102,.60]],[],.058);
        k.move(0);
        rod([[0,.45,0],[x*.55,.42,0],[x*.36,.23,0],[s*.104,.19,0]],.019);
      }
    }
    return;
  }
  if(item.form==='brazier'||item.form==='basin'){
    const fire=item.form==='brazier';
    const height=fire?1.0:.48;
    if(fire){
      box(.62,.13,.62,0,.071,0);
      box(.43,height-.25,.43,0,(height-.25)/2+.1,0);
      for(const x of [-.25,.25])for(const z of [-.25,.25])beam([x,.1,z],[x*.58,.68,z*.58],.027);
      ring(0,height-.14,0,.238,.038);
    }else{
      box(.74,.26,.74,0,.13,0);
      for(const side of [0,1,2,3]){
        move(side);box(.73,.24,.15,0,.37,.302);
      }
      move(0);ball(0,.30,0,.285,.014,.285,'blue',false,true);
    }
    if(fire)for(let i=0;i<13;i++){
      const angle=i*2.4,r= Math.sqrt(i/12)*.18;
      ball(Math.sin(angle)*r,height-.10+random(i)*.046,Math.cos(angle)*r,.054,.043,.042,i%3?'ember':'ash',true,true);
    }
    return;
  }
  if(item.form==='cube'){
    box(.37,.38,.36,0,.19,0,'skin',.024);
    return;
  }
  if(item.form==='lens'){
    ball(0,.205,0,.22,item.k?.072:.13,.22,'skin');
    return;
  }
  if(item.form==='inlay'){
    const r=1.67, points=Array.from({length:5},(_,i)=>[r*Math.sin(i*2*Math.PI/5),r*Math.cos(i*2*Math.PI/5)]);
    const project=(a,b,t)=>[mix(a[0],b[0],t),.006,mix(a[1],b[1],t)];
    const cells=[[0,0],[0,1],[1,0],[2,1],[0,2],[1,1],[2,0],[1,2],[2,2]];
    const [column,row]=cells[item.k];
    const clip=(a,b)=>{
      const steps=40;
      const samples=Array.from({length:steps+1},(_,i)=>project(a,b,i/steps)).map(([x,y,z])=>[x-(column-1)*1.16,y,z-(row-1)*1.16]).filter(([x,,z])=>Math.abs(x)<=.574&&Math.abs(z)<=.574);
      if(samples.length>1)beam(samples[0],samples.at(-1),.022,'silver',.022,high?10:6);
    };
    
    for(let i=0;i<5;i++)clip(points[i],points[(i+2)%5]);
    for(let i=0;i<24;i++){
      const p=i*Math.PI/12,q=p+Math.PI/12;
      clip([r*Math.cos(p),r*Math.sin(p)],[r*Math.cos(q),r*Math.sin(q)]);
    }
    return;
  }
  throw new Error('Missing form '+item.form);
}

async function maps(lod,condition,atlas){
  const key=`${lod}/${atlas}-${condition}`;
  if(!textureCache.has(key)){
    textureCache.set(key,Promise.all(['albedo','normal','orm'].map(channel=>textureLoader.loadAsync(
      new URL(`textures/${key}-${channel}.png`,output).href))).then(([map,normalMap,orm])=>{
      map.colorSpace=THREE.SRGBColorSpace;
      for(const tex of [map,normalMap,orm])tex.anisotropy=8;
      return {map,normalMap,aoMap:orm,roughnessMap:orm,metalnessMap:orm};
    }).catch(error=>{textureCache.delete(key);throw error;}));
  }
  return textureCache.get(key);
}

async function material(role,item,lod,condition,bare,geometryOnly){
  if(role in fixedColors){
    const glowing=['ember','flame'].includes(role);
    const color=bare?'#b3a38e':fixedColors[role];
    return new THREE.MeshStandardMaterial({name:role,color,roughness:.89,emissive:glowing&&!bare?color:0,emissiveIntensity:.60});
  }
  const atlas=role==='skin'?item.skin:secondaryAtlases[role]??role;
  const wood=woodSkins.has(atlas);
  const color=bare?new THREE.Color(wood?'#9a8566':'#aca294'):
    role==='skin'?new THREE.Color().setRGB(...item.palette.map(n=>n/255),THREE.SRGBColorSpace):new THREE.Color(namedColors[role]??'#b7ad99');
  const textures=bare||geometryOnly?{}:await maps(lod,condition,atlas);
  const strength=condition==='aged'?.73:.51;
  return new THREE.MeshStandardMaterial({name:role,color,...textures,metalness:bare?0:1,roughness:bare?.89:1,
    aoMapIntensity:.91,side:item.form==='roof'?THREE.DoubleSide:THREE.FrontSide,
    normalScale:new THREE.Vector2(strength,strength),
    userData:{atlas,uvGroup:wood?'wood':role==='skin'?'mineral':'detail',hueChannel:'baseColor',condition,normalStrength:strength}});
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue='',geometryOnly=false}={}){
  const design=await spec,item=design.items[graphic];
  if(!item||!['high','low'].includes(lod)||!['new','aged'].includes(condition))throw new Error('无效构件或材质。');
  const half=design.tileM/2, kitParts=kit(lod==='high',parseInt(graphic,16));
  if(item.form==='surface'||item.form==='flatRoof')floor(kitParts,item,half);
  else if(item.form==='roof')roof(kitParts,item,half);
  else if(item.form==='arch')arch(kitParts,item,half);
  else if(item.form==='hearth')hearth(kitParts,item);
  else if(item.form==='stair')stairs(kitParts,item,half);
  else adornment(kitParts,item);
  const fitted=['banner','rod','stakeFence','hearth','arch','lamp','brazier','candelabra','lens','cat','safe','bench','basin','cube','inlay','roof'].includes(item.form);
  let offset=[0,0,0], horizontalScale=1, verticalScale=1;
  if(fitted){
    const x=[],y=[],z=[];
    for(const part of Object.values(kitParts.parts)){
      for(let i=0;i<part.position.length;i+=3){
        x.push(part.position[i]);y.push(part.position[i+1]);z.push(part.position[i+2]);
      }
    }
    const target=item.spriteBox,anchor=item.foot,px=22/1.16,py=4/.126;
    const prop=!['arch','hearth','roof','inlay','stakeFence'].includes(item.form);
    const screenX=x.map((v,i)=>(v-z[i])*px);
    const screenY=y.map((v,i)=>(x[i]+z[i])*px-v*py);
    if(prop){
      horizontalScale=THREE.MathUtils.clamp((target[2]-target[0])/(Math.max(...screenX)-Math.min(...screenX)),.70,1.55);
      verticalScale=THREE.MathUtils.clamp((target[3]-target[1])/(Math.max(...screenY)-Math.min(...screenY)),.75,1.55);
    }
    let xShift=0;
    if(prop||item.form==='banner'||item.through){
      xShift=((target[0]+target[2])/2-anchor[0]-(Math.min(...screenX)+Math.max(...screenX))*horizontalScale/2)/(2*px);
    }
    const projectedY=y.map((v,i)=>(x[i]+z[i])*px*horizontalScale-v*py*verticalScale);
    const lift=((Math.min(...projectedY)+Math.max(...projectedY))/2-((target[1]+target[3])/2-anchor[1]))/py;
    offset=[xShift,THREE.MathUtils.clamp(lift,-.68,2.65),-xShift];
  }
  const model=new THREE.Group();
  model.name=`0x${graphic} · ${item.name}`;
  model.userData={graphic,lod,condition,hue:hue||null,version:design.version,pivotM:[0,0,0],heightZ:item.heightZ,
    collisionHeightM:item.height,form:item.form,axes:item.axes,visualOffsetM:offset};
  const meshes=await Promise.all(Object.entries(kitParts.parts).map(async ([role,data])=>{
    const g=new THREE.BufferGeometry();
    for(const [key,values] of Object.entries(data))g.setAttribute(key,new THREE.Float32BufferAttribute(values,key==='uv'?2:3));
    g.scale(horizontalScale,verticalScale,horizontalScale);
    g.translate(...offset);
    const mesh=new THREE.Mesh(g,await material(role,item,lod,condition,bare,geometryOnly));
    mesh.name=role;
    return mesh;
  }));
  model.add(...meshes);
  if(!bare&&hue){
    for(const mesh of meshes){
      const mat=mesh.material;
      if(!mat.userData.atlas)continue;
      applyComponentHue(mesh,{wood:'wood',mineral:'stone',detail:roleUsesMetal(mesh.name)?'metal':'detail'}[mat.userData.uvGroup],hue);
      if(mesh.material!==mat)mat.dispose();
    }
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
