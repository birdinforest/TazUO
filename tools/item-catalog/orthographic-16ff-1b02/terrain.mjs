import * as THREE from 'three';
import { lathe } from '../orthographic-0652-0a5f/furniture.mjs';
import { tile as previousTile } from '../orthographic-1270-16fe/surfaces.mjs';
import { ring } from '../orthographic-0e54-126f/decor.mjs';

const tau=Math.PI*2;
const axis=item=>item.axes[0]==='z'?1:0;

export function sheet(k,faces,role,reverse=false){
  if(!faces.length)return;
  const p=[],uv=[];
  for(const face of faces){
    for(let j=1;j<face.length-1;j++){
      for(const v of reverse?[face[0],face[j],face[j+1]]:[face[0],face[j+1],face[j]]){
        p.push(v[0],v[1],v[2]);uv.push(v[3],v[4]);
      }
    }
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  g.computeVertexNormals();
  k.put(g,role);
}

function tileGrid(k,item){
  const cells=item.cells.length?item.cells:[[3,3,1],[4,3,1],[3,4,1],[4,4,1]];
  const {box,beam,ball,random,high}=k,p=item.profile,n=item.phase,W=1.16,d=W/8;
  const wet=p==='water',tele=p==='teleporter';
  const grass=p==='grass',snow=p==='snow';
  const chosen=new Set(cells.map(([x,z])=>x+':'+z));
  if(p==='floor cracks'){
    const fork=[[-.364,.004,-.398],[-.198,.006,-.181],[-.083,.010,-.206],[.072,.017,-.053],[.175,.014,.112],[.327,.021,.236]];
    k.rod(fork,.010,'skin');
    for(const i of [1,3,4])beam(fork[i],[fork[i][0]+(i%2?-.10:.12),.010,fork[i][2]+.156],.007,'joints',.004,high?8:5);
    return;
  }
  if(p==='alchemical symbol'){
    k.move(n%2);
    box(W*.96,.059,W*.96,0,-.031,0,'skin',.013);
    const code=n-0x181D, r=.18+code%3*.027;
    const get=(a)=>[Math.cos(a)*r,.007,Math.sin(a)*r];
    const total=high?20:13;
    const circle=Array.from({length:total+1},(_,i)=>get(tau*i/total));
    k.rod(circle,.012,'engraving');
    for(let i=0;i<3+code%4;i++){
      const a=i*tau/(3+code%4)+code*.291,x=Math.cos(a),z=Math.sin(a);
      beam([x*r,.014,z*r],[x*(r+.153),.012,z*(r+.146)],.012,'engraving',.010,high?10:5);
    }
    for(const x of [-.095,.095])box(.077,.014,.014,x,.010,.016,'engraving',.003);
    return;
  }
  const surface=[],mark=[],underside=[],rim=[];
  const loc=(i,j,y)=>[(i/8-.5)*W,y,(j/8-.5)*W,i/8,1-j/8];
  const height=(i,j)=>{
    const e=i===0||j===0||i===8||j===8;
    return e?.002:(random(i+13*j)-.5)*(grass||snow?.027:wet?.010:.017);
  };
  for(const [i,j,t] of cells){
    const coords=[[i,j],[i+1,j],[i+1,j+1],[i,j+1]];
    const q=coords.map(([a,b])=>loc(a,b,height(a,b)));
    if(high&&(wet||snow)){
      const center=loc(i+.5,j+.5,q.reduce((sum,vertex)=>sum+vertex[1],0)/4+(wet?.002:.003));
      q.forEach((vertex,j)=>surface.push([vertex,q[(j+1)%q.length],center]));
    }else surface.push(q);
    underside.push(coords.slice().reverse().map(([a,b])=>loc(a,b,-.033)));
    for(const [dx,dz,index] of [[-1,0,3],[1,0,1],[0,-1,0],[0,1,2]]){
      if(chosen.has((i+dx)+':'+(j+dz)))continue;
      const A=q[index],B=q[(index+1)%4];
      rim.push([A,B,[B[0],-.033,B[2],B[3],B[4]],[A[0],-.033,A[2],A[3],A[4]]]);
    }
    if(high&&(grass||snow||wet)&&random(i+71*j)>.69){
      const [x,y,z]=loc(i+.5,j+.5,.011);
      if(grass)for(let k0=0;k0<3;k0++)beam([x+k0*.013,y,z],[x+k0*.023,y+.035+random(k0+j)*.027,z-.022],.004,'leaf',.002,6);
      if(snow)ball(x,.013,z,.038,.011,.043,'snowtop',true,true);
      if(wet)beam([x-.046,.014,z],[x+.040,.017,z+.032],.005,'wave',.004,6);
    }
  }
  if(tele)for(const [i,j] of item.mosaicCells){
    const u=(i+.5)*.5,v=(j+.5)*.5;
    const y=.008+height(Math.floor(u),Math.floor(v))*.20;
    const cap=high?[[-.22,-.235],[.17,-.226],[.233,-.152],[.226,.173],[.16,.236],[-.23,.218]]:
      [[-.229,-.231],[.23,-.23],[.23,.23],[-.23,.23]];
    mark.push(cap.map(([x,z])=>loc(u+x,v+z,y)));
  }
  sheet(k,surface,wet?'water':'skin');
  sheet(k,underside,'skin');sheet(k,rim,'skin');
  sheet(k,mark,'mosaicmark');
  if(tele&&high&&!mark.length){
    const [i,j]=cells[0];
    const [x,y,z]=loc(i+.5,j+.5,.003);
    box(.053,.007,.032,x,y,z,'engraving',.002);
  }
}

function rails(k,item){
  const {box,beam,ball,rod,move,random,high}=k;
  const n=item.phase,turn=n%2;
  move(turn);
  const bent=n>=0x18BC,damaged=n>=0x18B8&&n<=0x18BB;
  const span=1.16;
  for(const d of [-.241,.241]){
    const rail=Array.from({length:high?12:7},(_,i)=>{
      const t=i/(high?11:6);
      const x=bent?d+(.48*t*t):d+(.06*Math.sin(t*Math.PI)*(damaged?1:0));
      return [x,.049+(damaged?Math.sin(t*Math.PI)*.064:0),-span/2+span*t];
    });
    rod(rail,.019,'steel');
  }
  for(let j=0;j<7;j++){
    if(damaged&&j%3===1)continue;
    const t=(j+.4)/7,x=bent?.48*t*t:0,z=span*(t-.5);
    box(.73,.061,.091,x,.018,z,'timber',.008);
    if(high)for(const sx of [-.245,.246])ball(x+sx,.062,z,.015,.013,.014,'iron',true,true);
  }
}

function roof(k,item){
  const {box,beam,move,random,high}=k,n=item.phase;
  const A=1.16,north=n%2===1,shallow=n===0x193B||n===0x193C;
  move(north?1:0);
  const h=shallow?.25:.62,W=4,d=A/W;
  const quads=[];
  const p=(u,v)=>[(u-.5)*A,h*v,(v-.5)*A,u,v];
  quads.push([p(0,0),p(1,0),p(1,1),p(0,1)]);
  sheet(k,quads,'skin');
  for(let j=0;j<W;j++){
    for(let i=0;i<W;i++){
      const x=(i+.5)*d-A*.5,v=(j+.52)/W,z=(v-.5)*A,y=h*v;
      const geo=high?new THREE.IcosahedronGeometry(1,1):new THREE.BoxGeometry(1,1,1).toNonIndexed();
      geo.scale(d*.51,.033+random(j*W+i)*.025,d*.58);
      geo.rotateX(-Math.atan(h/A));
      k.put(geo,'skin',[x,y+.035,z]);
    }
  }
  for(const x of [-.56,.56])beam([x,-.020,-.58],[x,h-.025,.58],.020,'slateedge',.017);
}

function lighthouse(k,item){
  const {box,beam,ball,move,poly,high,random}=k,i=item.variant;
  move(axis(item));
  const style=item.style,W=1.16,sliver=item.sliver;
  if(style==='beacon'){
    const r=1.67, shoulder=.63, roof=.81;
    const square=(a,y)=>[[-a,y,-a],[a,y,-a],[a,y,a],[-a,y,a]];
    const bottom=square(r,.05),top=square(r*.42,shoulder),stone=[],glass=[];
    box(r*2,.24,r*2,0,-.115,0,'limestone',.059);
    box(r*1.96,.077,r*1.96,0,-.018,0,'rimstone',.035);
    box(r*.94,.086,r*.94,0,shoulder,0,'limestone',.029);
    const cap=[0,roof,0,.5,1];
    for(let j=0;j<4;j++){
      const n=(j+1)%4;
      glass.push([[...bottom[j],0,0],[...bottom[n],1,0],[...top[n],.85,.84],[...top[j],.15,.84]]);
      stone.push([[...top[j],0,0],[...top[n],1,0],cap]);
      if(high)beam(bottom[j],top[j],.019,'brass',.012,6);
    }
    sheet(k,glass,'beacon');
    sheet(k,stone,'limestone');
    if(high)for(const z of [.71,.93,1.16,1.38]){
      box(.014,.049,.23,r+.003,-.113,z,'engraving',.007);
      box(.23,.049,.014,z,-.113,r+.003,'engraving',.007);
    }
    return;
  }
  const part=style==='quoin';
  if(style==='cap'){
    if(i>=44){
      const wall=new THREE.CylinderGeometry(.146,.56,.61,high?12:8,1).toNonIndexed();
      k.put(wall,'limestone',[0,.305,0]);
      sliceLantern(k,.527,.394,.013);
    }else{
      const depth=sliver?.155:.446;
      poly([[-.407,0],[.410,0],[.394,.088],[.013,.465],[-.365,.088]],[],depth);
      if(high)for(const z of [-depth*.49,depth*.49])for(const slope of [-1,1]){
        for(const t of [.23,.46,.69,.89]){
          const x=.013+slope*.378*t,y=.465-.377*t;
          box(.034,.010,.008,x,y-.024,z,'rimstone',.003);
        }
      }
    }
    return;
  }
  if(part||style==='shell'){
    const width=sliver?.261:i%3===1?.73:1.13,depth=sliver?.192:.54,height=sliver?.232:.525;
    move(i%4);
    const tip=[[-width*.48,0],[width*.47,0],[width*.37,height*.51],[width*.227,height],[-width*.29,height],[-width*.445,height*.34]];
    poly(tip,[],depth,'skin');
    const z=depth*.51;
    for(let j=0;j<4;j++){
      const y=(j+.6)*height/4,shift=j*.036;
      box(width*.71-shift,.017,.014,-width*.033,y,z,'engraving',.004);
      if(high)ball(width*(j%2?.21:-.22),y+.052,z+.011,.018,.016,.016,'rimstone',true,true);
    }
    return;
  }
  if(style==='lantern'){
    const h=.575,w=sliver?.30:.915,turn=i<=20?i%3:1+i%3;
    move(turn);
    for(const x of [-w*.456,w*.46]){
      beam([x,0,-.251],[x,h,.109],.030,'brass',.024,high?9:5);
    }
    const face=high?new THREE.SphereGeometry(1,15,10):new THREE.SphereGeometry(1,9,7);
    face.scale(w*.384,h*.52,.116);
    face.rotateX(-.37);
    k.put(face.toNonIndexed(),'beacon',[0,h*.34,-.059]);
    for(const z of [-.266,.275])box(w,.056,.110,0,z<0?.089:h*.792,z,'rimstone',.007);
    if(high)beam([-w*.403,h*.62,.029],[w*.397,h*.62,.027],.024,'brass',.017);
  }
}

function sliceLantern(k,r,y,d){
  k.box(r,.055,r,0,y+d,0,'beacon',.025);
  k.box(r+.102,.045,r+.102,0,y+d+.05,0,'limestone',.013);
}

function fallingLava(k,item){
  const {box,ball,beam,move,high,random}=k,style=item.style,n=item.variant;
  move(item.phase<0x1A47?1:0);
  if(style==='flecks'){
    const count=high?17:10;
    for(let i=0;i<count;i++){
      const a=i*2.399,r=Math.sqrt(i/count)*(.108+(n-45)*.021),x=Math.cos(a)*r,z=Math.sin(a)*r;
      ball(x,.012+(random(i)*.086),z,.021,.013+.009*random(i+3),.018,i%2?'melt':'lava',true);
    }
    return;
  }
  if(style==='lava'){
    const cells=item.cells.length?item.cells:[[3,3,2],[3,4,2],[4,3,2],[4,4,2]];
    return previousTile(k,{...item,cells,style:'lava'});
  }
  const lip=style==='lip',splash=style==='splash';
  const width=1.16,height=lip?.59:splash?.402:Math.max(1.04,(item.spriteHeightPx-22)*.0315),rows=high?15:8,cols=high?14:8;
  const face=[],back=[];
  const p=(i,j,depth)=>{
    const u=i/cols,v=j/rows;
    const wobble=Math.sin(u*tau*2+n*.52)*.021*Math.sin(v*Math.PI);
    const z=lip?(1-v)**2*.73:splash?.59*(1-v)+.12*Math.sin(u*Math.PI)*Math.sin(v*Math.PI):
             .024*Math.sin(u*tau*1.3+n*.77)*Math.sin(v*Math.PI);
    const y=lip?height*(.33+.67*v)-.024+Math.sin(u*tau)*.016:
      splash?height*(v**.90)+.061*Math.sin(u*Math.PI)*v:
      height*v+.012*Math.sin(u*tau*1.7);
    return [(u-.50)*width+wobble,y,z+depth,u,v];
  };
  for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){
    face.push([p(i,j,0),p(i+1,j,0),p(i+1,j+1,0),p(i,j+1,0)]);
    back.push([p(i,j,-.040),p(i+1,j,-.040),p(i+1,j+1,-.040),p(i,j+1,-.040)]);
  }
  sheet(k,face,style==='fall'?'lavafall':'lava',true);
  sheet(k,back,'skin');
  if(splash||lip)for(let i=0;i<(high?12:7);i++){
    const x=(i/(high?11:6)-.5)*width;
    ball(x,.037+.064*random(i),.551+.117*random(i+4),.067,.031+.028*random(i+11),.067,'melt',true);
  }
}

export function terrain(k,item){
  if(item.profile==='lava')return fallingLava(k,item);
  if(item.profile==='lighthouse')return lighthouse(k,item);
  if(item.profile==='roof tile')return roof(k,item);
  if(item.profile==='track')return rails(k,item);
  return tileGrid(k,item);
}

function segment(k,item,angle,center,role){
  const {box,beam,ball,random,high,move}=k;
  const [x0,z0]=center,r=.72,t=.176,base=.048;
  const variant=item.variant,segments=high?14:8;
  const y=variant>=15&&variant<=33?.271:.209;
  const patch=[];
  for(let j=0;j<segments;j++){
    const a=angle+j/segments*.949,b=angle+(j+1)/segments*.949;
    const inner=r-t;
    const point=(a,r,h)=>[x0+Math.cos(a)*r,h,z0+Math.sin(a)*r,a/tau,r];
    patch.push([point(a,inner,y),point(a,r,y),point(b,r,y),point(b,inner,y)]);
    patch.push([point(a,r,base),point(b,r,base),point(b,r,y),point(a,r,y)]);
    patch.push([point(a,inner,base),point(a,inner,y),point(b,inner,y),point(b,inner,base)]);
    if(high&&j%3===0){
      const v=(a+b)*.50;
      beam([x0+Math.cos(v)*inner,y+.010,z0+Math.sin(v)*inner],[x0+Math.cos(v)*r,y+.010,z0+Math.sin(v)*r],.010,'rimstone',.006,6);
    }
  }
  sheet(k,patch,role);
}

export function waterwork(k,item){
  const {box,ball,beam,rod,move,random,high}=k;
  const p=item.profile,n=item.variant,gold=item.skin==='sand';
  const w=1.16;
  if(p==='pool'){
    const tank=item.phase===0x17F4,r=tank?.366:.575;
    if(tank)lathe(k,[[0,0],[r*.82,0],[r*.96,.058],[r,.223],[r*.916,.251],[r*.81,.249],[r*.77,.085],[0,.037]],0,0,0,'marble');
    const h=tank?.203:.006;
    lathe(k,[[0,0],[r,0],[r*.985,.018],[0,.018]],0,h,0,'water');
    if(high)for(let i=0;i<3;i++)ring(k,r*(.35+.18*i),.004,0,h+.021+(i*.002),0,'wave');
    return;
  }
  const base=gold?'sand':'marble',edge=n<7;
  if(n>=15&&n<=33){
    const surface=[
      [[-.57,.008,-.57,0,0],[.57,.008,-.57,1,0],[.57,.008,.57,1,1],[-.57,.008,.57,0,1]]
    ];
    sheet(k,surface,'poolwater');
    const point=(t,y,s=0)=>{
      const u=(t-.5)*1.18,v=-.65+.61*(t-.5)**2+s;
      return [(v+u)*.72,y,(v-u)*.72];
    };
    const stone=[],segments=high?18:11;
    for(let j=0;j<segments;j++){
      const a=j/segments,b=(j+1)/segments;
      const sample=(t,y,d)=>[...point(t,y,d),t,d*6];
      stone.push([sample(a,.22,0),sample(a,.23,.09),sample(b,.23,.09),sample(b,.22,0)]);
      stone.push([sample(a,.048,.09),sample(a,.23,.09),sample(b,.23,.09),sample(b,.048,.09)]);
    }
    sheet(k,stone,base);
    lathe(k,[[0,0],[.081,0],[.093,.062],[.074,.122],[.053,.143],[0,.143]],.088,.015,.088,base);
    if(n>15){
      for(let j=0;j<(high?25:13);j++){
        const t=(j+.4)/(high?25:13);
        const height=.27+Math.sin(Math.PI*t)*(.043+.12*random(j+n));
        const [x,y,z]=point(t,height,.03+random(2*j)*.12);
        ball(x,y,z,.013,.018,.014,'spray',true);
      }
      if(high)for(const t of [.19,.35,.51,.67,.81]){
        rod([point(t,.229,.068),point(t,.352+.025*Math.sin(n),.16),point(t,.131,.34)],.006,'wave');
      }
    }
    return;
  }
  move(n%4);
  if(edge){
    if(n===3){
      const w=.110;
      box(w,.028,.104,0,.014,0,'rimstone',.007);
      return;
    }
    const count=n===2||n===4?5:7;
    for(let i=0;i<count;i++){
      const t=(i+.5)/count;
      const x=(t-.5)*.951,d=n===2||n===4?.218:.281+(1-t)*.244;
      box(.951/count-.009,.157,d,x,.076,-.258+(n%2?.192:0),base,.023);
      if(high)beam([x-.046,.159,-.33],[x+.048,.166,-.30],.011,'rimstone',.007,6);
    }
    return;
  }
  if(n===13){
    lathe(k,[[0,0],[.25,0],[.273,.089],[.204,.162],[.162,.281],[.145,.379],[.097,.49],[0,.522]],0,0,0,base);
    box(w,.047,w,0,.018,0,'poolwater',.006);
    if(high)ring(k,.202,.013,0,.164,0,'rimstone');
    return;
  }
  const corner=n===12||n===14||n>=38;
  if(corner){
    box(w,.038,w,0,.024,0,'poolwater',.003);
    segment(k,item,-.75,[-.47,.45],base);
    segment(k,item,-.49,[-.48,.45],base);
  }else{
    const R=.566;
    const wet=[];
    const ramp=((n%4)*.027);
    for(let i=0;i<18;i++){
      const a=i/18*Math.PI,b=(i+1)/18*Math.PI,p0=[0,.044,.172,.5,.5],P=(t)=>[Math.cos(t)*R,.044,.172-Math.sin(t)*R,.5+Math.cos(t)*.5,.5-Math.sin(t)*.5];
      wet.push([p0,P(a),P(b)]);
    }
    sheet(k,wet,'water');
    const off=[0,.334];
    segment(k,item,-2.66,off,base);
    if(!item.sliver)segment(k,item,-1.78,off,base);

  }
}
