import * as THREE from 'three';

const face=item=>item.axes[0]==='z'?1:0;
const clamp=THREE.MathUtils.clamp;
const tau=Math.PI*2;

function texturedPlane(k,quads,role){
  if(!quads.length)return;
  const xyz=[],uv=[];
  for(const vertices of quads){
    for(let j=1;j<vertices.length-1;j++){
      for(const index of [0,j+1,j]){
        const [x,y,z,u,v]=vertices[index];
        xyz.push(x,y,z);uv.push(u,v);
      }
    }
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(xyz,3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  g.computeVertexNormals();
  k.put(g,role);
}

export function tile(k,item){
  const {box,ball,beam,patch,random,move,high}=k;
  const N=8,W=1.16,S=W/N;
  const cells=item.cells.length?item.cells:[[3,3,1],[3,4,1],[4,3,1],[4,4,1]];
  const lava=item.style==='lava',vitreous=item.style==='water',insignia=item.style==='insignia';
  const rock=item.style==='sandstone',grate=item.style==='metal floor',stain=item.style==='blood';
  if(grate){
    for(const x of [-.545,.545])box(.068,.060,1.16,x,-.028,0,'skin',.009);
    for(const z of [-.545,.545])box(1.16,.060,.069,0,-.028,z,'skin',.009);
    for(let j=-3;j<=3;j++){
      const p=j*.138;
      box(.037,.042,1.077,p,-.015,0,'iron');
      if(high)box(1.088,.026,.027,0,-.038,p,'wrought');
    }
    return;
  }
  if(rock){
    const split=W/3;
    for(let j=0;j<3;j++)for(let i=0;i<3;i++){
      const x=(i-1)*split,z=(j-1)*split;
      box(split-.014,.076,split-.012,x,-.043+(random(i+j*3)-.5)*.010,z,'skin',.019);
    }
    return;
  }
  if(vitreous){
    box(1.158,.024,1.158,0,-.013,0,'water',.006);
    return;
  }
  if(stain){
    for(const [i,j] of cells){
      const x=(i-3.5)*S,z=(j-3.5)*S;
      ball(x,.003+random(i+7*j)*.009,z,S*.43,.010,S*.42,'blood',true);
    }
    return;
  }
  const faces={skin:[],lava:[],melt:[],inlay:[],ivory:[]};
  const at=(i,j)=>[(i/N-.5)*W,(j/N-.5)*W];
  const occupied=new Map(cells.map(([i,j,z])=>[i+':'+j,z]));
  const heights=(i,j)=>{
    const border=i===0||i===N||j===0||j===N;
    return border?.003:(random(i*37+11*j)-.38)*(lava?.043:.019);
  };
  const continuousHot=(u,v)=>{
    const x=clamp(u-.5,0,N-1),y=clamp(v-.5,0,N-1);
    const i=Math.floor(x),j=Math.floor(y),a=x-i,b=y-j;
    const sample=(r,c)=>occupied.get(Math.min(r,N-1)+':'+Math.min(c,N-1))===2?1:0;
    return THREE.MathUtils.lerp(
      THREE.MathUtils.lerp(sample(i,j),sample(i+1,j),a),
      THREE.MathUtils.lerp(sample(i,j+1),sample(i+1,j+1),a),b);
  };
  function clip(points,threshold){
    const mix=THREE.MathUtils.lerp;
    const selected=[];
    for(const [i,a] of points.entries()){
      const b=points[(i+1)%points.length],u=a[5]-threshold,v=b[5]-threshold;
      if(u>=0)selected.push(a.slice(0,5));
      if((u>0&&v<0)||(u<0&&v>0)){
        const t=u/(u-v);
        selected.push(a.slice(0,5).map((n,j)=>mix(n,b[j],t)));
      }
    }
    return selected;
  }
  for(const [i,j,z] of cells){
    const key=insignia&&z===2?item.profile==='pirate symbol'?'ivory':'inlay':'skin';
    const quad=[[i,j],[i+1,j],[i+1,j+1],[i,j+1]].map(([a,b])=>{
      const [x,y]=at(a,b);
      return [x,heights(a,b)+(key==='inlay'?.013:0),y,a/N,1-b/N];
    });
    faces[key].push(quad);
    if(lava){
      const N0=high?3:2,mix=THREE.MathUtils.lerp;
      const get=(a,b)=>{
        const u=i+a,v=j+b,[x,z]=at(u,v);
        const y=mix(mix(quad[0][1],quad[1][1],a),mix(quad[3][1],quad[2][1],a),b);
        return [x,y+.006,z,u/N,1-v/N,continuousHot(u,v)];
      };
      for(let b=0;b<N0;b++)for(let a=0;a<N0;a++){
        const q=[get(a/N0,b/N0),get((a+1)/N0,b/N0),get((a+1)/N0,(b+1)/N0),get(a/N0,(b+1)/N0)];
        const boundary=clip(q,.49+(random(i*11+j)-.5)*.10);
        if(boundary.length>=3)faces.lava.push(boundary);
      }
    }
    for(const [di,dj,edge] of [[-1,0,3],[0,-1,0],[1,0,1],[0,1,2]]){
      if(occupied.has((i+di)+':'+(j+dj)))continue;
      const p=quad[edge],q=quad[(edge+1)%4];
      faces.skin.push([p,q,[q[0],-.053,q[2],q[3],q[4]],[p[0],-.053,p[2],p[3],p[4]]]);
    }
    if(lava&&high&&z===2&&random(i+13*j)>.32){
      const [x,v]=at(i,j);
      const t=.018+.061*random(i*3+j);
      beam([x+.006,heights(i,j)+.014,v+t],[x+.098,heights(i+1,j)+.015,v+S*.74],.008,'melt',.005,6);
    }
    if(insignia&&high&&z===2){
      const [x,v]=at(i,j);
      beam([x+.017,quad[0][1]+.019,v+.029],[x+.122,quad[1][1]+.018,v+.019],
        .009,item.profile==='pirate symbol'?'ivory':'inlay',.007,6);
    }
  }
  if(insignia&&cells.length>36&&item.profile!=='pirate symbol'){
    const w=W-.024;
    for(let i=0;i<4;i++){
      move(i);
      box(w,.032,.037,0,.016,-w*.50,'borderstone',.008);
    }
    move(0);
  }
  for(const [role,quads] of Object.entries(faces))texturedPlane(k,quads,role);
  // Solid underside gives low-camera views the same attachment plane as adjacent floor Graphic IDs.
  const bottom=cells.map(([i,j])=>[[i,j+1],[i+1,j+1],[i+1,j],[i,j]]
    .map(([a,b])=>{const [x,z]=at(a,b);return [x,-.054,z,a/N,b/N];}));
  texturedPlane(k,bottom,'skin');
}

export function hanging(k,item){
  const {box,beam,ball,rod,move,high,random}=k;
  const p=item.profile,n=item.phase,style=item.style;
  const isBanner=/banner/.test(p),sash=p==='curtain sash',rag=p==='necromancer banner';
  move(face(item));
  const tall=clamp(item.spriteHeightPx*.031,.38,2.95);
  const hang=clamp(item.widthPx*.043,.26,1.35);
  if(item.hanger){
    beam([-.209,.142,0],[.208,.302,.044],.033,'timber',.023,high?9:5);
    rod([[.20,.298,.040],[.227,.375,.075],[.174,.402,.088]],.024,'wrought');
    return;
  }
  const W=isBanner?hang*.88:hang,H=sash?tall*.65:tall*.95;
  const count=high?23:11,rows=high?9:5,quads=[];
  const pennon=style==='pennon',swallow=style==='quartered'&&n%3===2;
  const strip=style==='border'||style==='pennon';
  const point=(u,v)=>{
    const arch=Math.sin(u*Math.PI);
    if(sash){
      const dir=n===0x12ED?-1:1,along=dir>0?u:1-u;
      const y=H*(.04+.83*along+v*(.10+.38*arch))-(1-v)*H*.19*arch;
      const z=W*.079*Math.sin(v*25.9+u*2.8)*Math.sin(u*Math.PI);
      return [(u-.5)*W,y,z,u,v];
    }
    const pinned=0;
    const rip=rag?(Math.sin(u*67)*.026+Math.sin(u*27)*.054)*(1-v):0;
    const opening=pennon?Math.abs(u-.5)*H*.30:swallow?Math.max(0,.51-Math.abs(u-.5)*2.75)*H*.27:
      strip?Math.abs(u-.5)**1.3*.088:isBanner?(Math.sin(u*26)*.016):0;
    const depth=Math.sin(u*(isBanner?21:37)+v*.43)*(W*(isBanner?.033:.071))*(.68+.38*(1-v));
    const sway=(1-v)**2*(isBanner?.047:.018)*Math.sin(n*7.13);
    return [(u-.5)*W*(pennon?.76+v*.24:1)+sway,H*v+pinned*(1-v)+opening*(1-v)+rip,depth,u,v];
  };
  for(let i=0;i<count;i++)for(let j=0;j<rows;j++){
    const u=i/count,v=j/rows,a=(i+1)/count,b=(j+1)/rows;
    quads.push([point(u,v),point(a,v),point(a,b),point(u,b)]);
  }
  texturedPlane(k,quads,'skin');
  if(isBanner){
    const pole=rag?'wrought':'timber';
    beam([-W*.59,H+.040,-.021],[W*.63,H+.067,.011],.025,pole,.023,high?12:7);
    for(const x of [-W*.534,W*.571]){
      ball(x,H+.053,.019,.047,.033,.037,rag?'steel':'brass',true);
      if(high)rod([[x,H+.025,.011],[x-.036,H+.099,.013],[x+.024,H+.135,.035]],.012,'wrought');
    }
    if(high){
      const border=[];
      for(let i=0;i<=20;i++)border.push(point(i/20,.022).slice(0,3).map((a,j)=>j===2?a+.013:a));
      rod(border,.010,'borderthread');
    }
  }else if(sash){
    const pts=Array.from({length:high?15:8},(_,i)=>point(i/(high?14:7),.13).slice(0,3));
    rod(pts,.014,'linen');
  }else{
    box(W+.026,.042,.039,0,H+.008,0,'trim',.006);
    if(high)for(let i=0;i<6;i++){
      const u=(i+.24)/6,x=(u-.5)*W;
      beam([x,H-.033,.031],[x,H+.029,.031],.008,'thread',.007,6);
    }
  }
}

export function shield(k,item){
  const {box,beam,ball,poly,rod,move,high}=k;
  move(face(item));
  const oval=item.shape==='oval',w=.61,h=.82;
  if(oval){
    const shell=new THREE.SphereGeometry(1,high?24:12,high?16:8).toNonIndexed();
    shell.scale(w*.55,h*.51,.068);k.put(shell,'skin',[0,h*.49,0]);
  }else{
    poly([[-w*.55,h*.94],[w*.56,h*.94],[w*.489,h*.58],[w*.314,h*.227],[0,.00],[-w*.31,h*.218],[-w*.49,h*.571]],[],.076);
  }
  const border=oval?Array.from({length:high?25:13},(_,j)=>{
    const a=j*tau/(high?24:12);return [Math.cos(a)*w*.521,h*.49+Math.sin(a)*h*.482,.053];
  }):[[-w*.52,h*.918,.055],[w*.53,h*.918,.055],[w*.453,h*.57,.055],[w*.30,h*.235,.055],[0,.028,.055],[-w*.29,h*.22,.055],[-w*.46,h*.57,.055],[-w*.52,h*.918,.055]];
  rod(border,.020,'brass');
  if(item.style==='serpent'||item.style==='swept'){
    const bend=[];
    for(let i=0;i<=16;i++){
      const t=i/16; bend.push([Math.sin(t*Math.PI*2.7)*w*.266,h*(.17+t*.65),.080]);
    }
    rod(bend,.021,item.style==='serpent'?'red':'ivory');
    ball(bend.at(-1)[0],bend.at(-1)[1]+.014,.082,.038,.041,.021,'brass',true);
  }else{
    for(const side of [-1,1]){
      beam([side*w*.29,h*.73,.082],[-side*w*.28,h*.265,.080],.020,item.style==='crossed'?'steel':'brass',.007,high?10:6);
      if(item.style==='crossed')beam([side*w*.46,h*.18,.018],[-side*w*.44,h*.91,.020],.016,'steel',.008,high?8:5);
    }
    ball(0,h*.496,.084,.054,.052,.027,'steel',true);
  }
  if(high)for(const [x,y,z] of border.filter((_,j)=>j%4===0))ball(x,y,z+.016,.018,.018,.012,'steel',true,true);
}

export function ironwork(k,item){
  const {box,beam,ball,rod,poly,move,high}=k,p=item.profile,n=item.phase;
  const orientation=face(item);
  move(orientation);
  if(p==='light bulb'){
    const r=.034,h=.316;
    beam([-.02,.059,0],[-.02,h,0],r,n===0x16F5||n===0x16F7?'lampglass':'skin',r*.91,high?15:8);
    for(const y of [.053,h+.004])beam([-.02,y-.019,0],[-.02,y+.019,0],r*1.16,'wrought',r*1.10,high?13:7);
    return;
  }
  if(p==='pipe'){
    if(n===0x16DA||n===0x16DF){
      for(const [w,h,y] of [[.284,.432,.366],[.229,.354,.732],[.167,.244,1.006]]){
        ball(0,y,0,w*.512,h*.50,w*.53,'skin',true);
        beam([0,y-h*.43,0],[0,y+h*.39,0],w*.418,'wrought',w*.428,high?12:7);
      }
      for(const y of [.201,.547,.873]){
        rod([[0,y,.023],[.198,y,.041],[.311,y+.042,.088]],.031,'wrought');
        ball(.316,y+.050,.090,.045,.048,.036,'steel',true,true);
      }
      return;
    }
    const outlet=[0x16B5,0x16B6,0x16DB,0x16DC].includes(n),tube=[0x16B7,0x16DD].includes(n);
    const h=clamp(item.spriteHeightPx*.031,.15,1.74),d=outlet?.151:.375,r=outlet?.109:.064;
    const nodes=outlet?[[-.108,.101,.014],[0,.105,.024],[.133,.106,.016]]:
      tube?[[0,0,0],[0,h*.70,0],[.014,h*.94,.037],[.061,h,.034]]:
      [[-.032,0,0],[-.040,h*.31,0],[.061,h*.49,-.051],[.130,h*.72,-.036],[.154,h*.92,.019]];
    rod(nodes,r,'skin');
    for(const pos of [nodes[0],nodes[Math.floor(nodes.length/2)],nodes.at(-1)]){
      ball(...pos,r*.54,r*.42,r*.53,'wrought',true,true);
      if(outlet)beam([pos[0]-.023,pos[1],pos[2]],[pos[0]+.013,pos[1],pos[2]],r*1.1,'wrought',r*1.01,high?13:7);
    }
    if(!tube&&!outlet){
      for(const y of [h*.27,h*.52])rod([[-.039,y,0],[-.081,y+.031,-d*.32],[-.146,y+.077,-d*.61]],r*.62,'wrought');
    }
    return;
  }
  if(p==='shackle'||p==='shackles'){
    const h=clamp(item.spriteHeightPx*.031,.87,1.8);
    beam([0,0,0],[0,h,0],.032,'skin',.026,high?10:6);
    for(let i=0;i<5;i++){
      const g=new THREE.TorusGeometry(.048,.009,high?8:5,high?18:11).toNonIndexed();
      if(i%2===0)g.rotateY(Math.PI/2);
      k.put(g,'wrought',[.051,h*.88-i*.062,.037]);
    }
    return;
  }
  if(p==='vent'||p==='wall vent'){
    const floor=p==='vent',w=item.partial?.54:.87,h=floor?.333:.975;
    if(floor){
      const foot=n===0x16EE||n===0x16EF?.225:.055,d=.84;
      for(const x of [-w*.469,w*.469])box(.077,foot+.051,d,x,foot*.50,0,'wrought',.015);
      for(const z of [-d*.469,d*.469])box(w,foot+.052,.069,0,foot*.50,z,'wrought',.015);
      for(let j=0;j<(high?7:5);j++)box(.039,.042,d*.902,(j/(high?6:4)-.5)*w*.79,foot+.010,0,'skin',.007);
      if(high)for(const z of [-d*.31,d*.31])box(w*.87,.025,.029,0,foot-.029,z,'steel',.005);
      return;
    }
    const radius=.042;
    for(const x of [-w*.497,w*.497])box(.080,h+.062,.092,x,h*.50,0,'wrought',.009);
    for(const y of [.035,h-.039])box(w,.074,.087,0,y,0,'wrought',.009);
    const rows=high?10:7;
    for(let i=0;i<rows;i++){
      const y=(i+1)*h/(rows+1);
      beam([-w*.44,y,.011],[w*.44,y-.033,.041],radius*.58,'skin',radius*.48);
    }
    if(high)for(const x of [-w*.46,w*.46])for(const y of [.11,h-.11])ball(x,y,.057,.019,.019,.013,'steel',true,true);
    return;
  }
  if(p==='metal stairs'){
    const W=1.16,H=.608;
    for(let j=0;j<4;j++){
      const y=(j+1)*H/4,T=W/4;
      box(W,.041,T,0,y,-.58+(j+.5)*T,'skin',.009);
      for(const x of [-.53,.527])box(.088,y,T-.008,x,y*.50,-.58+(j+.5)*T,'wrought',.014);
      if(high)for(let i=0;i<6;i++)box(.017,.009,T*.87,(i-2.5)*.159,y+.022,-.58+(j+.5)*T,'steel',.002);
    }
    return;
  }
  const h=clamp(item.height||item.spriteHeightPx*.031,.94,3.28);
  const w=item.partial?.44:1.16;
  if(p==='metal arch'){
    const pts=[];
    for(let i=0;i<=12;i++){
      const a=i*Math.PI/12;pts.push([Math.cos(a)*w*.41,h*.56+Math.sin(a)*h*.298]);
    }
    poly([[-w*.5,0],[-w*.5,h],[w*.5,h],[w*.5,0],[w*.407,0],...pts,[-w*.407,0]],[],.141,'skin');
    for(const x of [-w*.455,w*.455]){
      box(.069,h,.175,x,h*.50,0,'wrought');
      if(high)for(const y of [.22,.62,h-.185])ball(x,y,.091,.020,.018,.017,'steel',true,true);
    }
    return;
  }
  if([0x16E4,0x16E5,0x16E6,0x16E9,0x16EB].includes(n)){
    const side=(n===0x16E4||n===0x16E5)?.247:.151;
    box(side,h,side,0,h*.50,0,'skin',.022);
    for(const x of [-side*.49,side*.49])for(const z of [-side*.49,side*.49]){
      box(.031,h,.035,x,h*.50,z,'wrought',.007);
      if(high)for(const y of [.08,h*.25,h*.48,h*.72,h-.085])ball(x,y,z,.013,.017,.015,'steel',true,true);
    }
    return;
  }
  box(w,h,.132,0,h*.50,0,'skin',.018);
  for(const x of [-w*.462,w*.462])box(.053,h,.174,x,h*.50,0,'wrought',.011);
  for(const y of [.075,h*.32,h*.67,h-.071])box(w,.056,.176,0,y,0,'wrought',.008);
  if(n>=0x138F&&n<=0x1396){
    box(w*.51,h*.125,.022,0,h*.46,.081,'wrought',.006);
    const shades=['red','brass','leaf'];
    for(let i=0;i<3;i++)box(w*.12,h*.076,.029,(i-1)*w*.137,h*.46,.103,shades[i],.004);
  }
  if(high)for(let i=0;i<7;i++){
    const y=(i+.5)*h/7;for(const x of [-w*.46,w*.46])ball(x,y,.091,.016,.017,.010,'steel',true,true);
  }
}
