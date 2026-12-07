import * as THREE from 'three';

const tau = 2 * Math.PI;
const range = n => Array.from({length:n}, (_, i) => i);
const within = (value, a, b) => value >= a && value <= b;

function cylinder(k, radius, height, x, y, z, role = 'skin', upper = radius) {
  k.put(new THREE.CylinderGeometry(upper,radius,height,k.high?20:12).toNonIndexed(),role,[x,y,z]);
}
function ring(k, radius, tube, position, role = 'skin', horizontal = false) {
  const geometry = new THREE.TorusGeometry(radius,tube,k.high?8:6,k.high?28:16).toNonIndexed();
  if (horizontal) geometry.rotateX(-Math.PI/2);
  k.put(geometry,role,position);
}
function lathe(k, curve, x, y, z, role = 'skin') {
  k.put(new THREE.LatheGeometry(curve.map(([r,h])=>new THREE.Vector2(r,h)),k.high?28:16).toNonIndexed(),role,[x,y,z]);
}
function pebble(k,x,y,z,w,h,d,role='skin') {
  k.ball(x,y,z,w,h,d,role,true,false);
}
function plank(k,a,b,width,role='timber') {
  k.beam(a,b,width,role,width*.47);
}
function bone(k,a,b,r) {
  k.beam(a,b,r*.66,'bone',r*.62,k.high?8:6);
  for (const p of [a,b]) k.ball(...p,r,r*.86,r*.82,'bone',false,true);
}
function flames(k,x,y,z,h=.14) {
  k.ball(x,y+h*.46,z,h*.25,h*.54,h*.25,'flametex');
}
function tin(k,x,y,z,w,h,d,role='skin') {
  const p = [[-w*.5,0],[w*.5,0],[w*.42,h],[-w*.42,h]];
  const shape = new THREE.Shape(p.map(([a,b])=>new THREE.Vector2(a,b)));
  const bevel=k.high ? Math.min(.003,h*.11,d*.07,w*.045):0;
  const geo = new THREE.ExtrudeGeometry(shape,{depth:d-2*bevel,bevelEnabled:Boolean(bevel),
    bevelSize:bevel,bevelThickness:bevel,bevelSegments:2});
  geo.translate(0,0,-d/2+bevel);
  k.put(geo,role,[x,y,z]);
}
function patch(k,i) {
  const {profile:p,sequence:s} = i;
  const W = 1.16;
  if(p==='target tile'&&i.widthPx<5){
    k.box(.030,.007,.030,0,.003,0,'limestone',.001);
    return;
  }
  if (p==='hole') {
    for(const side of [-1,1]){
      k.box(.18,.072,W,side*.49,.035,0,'limestone',.008);
      k.box(.80,.072,.18,0,.035,side*.49,'limestone',.008);
    }
    return;
  }
  if (p==='floor cracks'||p==='wall cracks') {
    const wall = p==='wall cracks';
    const direction=i.axes[0]==='x'?1:-1;
    const toWorld=(u,v)=>{
      const px=u*i.widthPx,py=v*i.spriteHeightPx;
      const factor=1.16/44;
      return wall?[u*.51,(.57-v)*1.16,.015]:[(py+px)*factor,.003,(py-px)*factor];
    };
    const points=range(6).map(j=>{
      const u=(j-2.5)*.16;
      const v=direction*u*.69+(k.random(j+5)-.5)*.25;
      return [u,v];
    });
    k.rod(points.map(([u,v])=>toWorld(u,v)),wall?.009:.007,'joints');
    for(const j of [1,2,4]){
      const [u,v]=points[j], sign=j%2?-1:1;
      k.rod([toWorld(u,v),toWorld(u+.069,v+sign*.115),toWorld(u+.18,v+sign*.23)],.005,'joints');
    }
    return;
  }
  if (p==='rug'||p==='bearskin rug'||p==='target tile') {
    const hide=p==='bearskin rug';
    if(hide){
      const first=i.phase>=0x1E53?0x1E53:i.phase>=0x1E49?0x1E49:i.phase>=0x1E40?0x1E40:0x1E36;
      const piece=(i.phase-first)%9;
      const tile=W/2;
      const center=[[.015,.06],[tile,.02],[tile,.29],[.25,.36],[.19,tile],[-.095,tile],[-.13,.25],[-.19,.17]];
      const east=[[-tile,.02],[-.33,-.06],[-.10,-.05],[.04,-.18],[.22,-.15],[.17,.07],[.3,.19],[.13,.35],[-.32,.30],[-tile,.29]];
      const south=[[-.095,-tile],[.19,-tile],[.23,-.26],[.155,-.13],[.19,-.045],[.078,.075],[-.076,.02],[-.17,-.17]];
      const radial=range(12).map(j=>{
        const a=j*tau/12,r=.13+.13*k.random(j);
        return [r*Math.cos(a),r*Math.sin(a)*.8];
      });
      const outline=piece===8?center:piece===7?east:piece===3?south:i.coverage>.47?east:radial;
      const surface=new THREE.Shape(outline.map(([x,z])=>new THREE.Vector2(x,-z)));
      const geo=new THREE.ExtrudeGeometry(surface,{depth:.024,bevelEnabled:false});
      geo.rotateX(-Math.PI/2);
      k.put(geo,'skin');
      if(k.high) {
        const outlinePoints=outline.map(([x,z])=>new THREE.Vector2(x,z));
        const triangulation=THREE.ShapeUtils.triangulateShape(outlinePoints,[]);
        for(const [a,b,c] of triangulation) {
          const here=outlinePoints[a].clone().add(outlinePoints[b]).add(outlinePoints[c]).multiplyScalar(1/3);
          k.ball(here.x,.024,here.y,.031,.005,.023,'skin',false,true);
        }
      }
    } else {
      k.box(W,.024,W,0,.012,0,p==='target tile'?'skin':'wovenfield',0);
      if(k.high&&p==='rug') {
        for(const x of [-.372,.372])for(const z of [-.36,.36])
          k.box(.036,.003,.047,x,.0255,z,'rughem',.001);
      }
      if(p==='target tile') return;
      const edge=i.sequence%9;
      for(const sign of [-1,1]){
        if(edge===0 || edge===2 || edge===3 || edge===5 || edge===6 || edge===8)
          k.box(.024,.008,W-.009,(edge%3===0?-1:1)*.558,.025,0,'rughem',0);
        if(edge<3 || edge>5) k.box(W-.009,.008,.023,0,.025,(edge<3?-1:1)*.558,'rughem',0);
        k.box(.03,.008,.24,sign*.21,.025,0,'linen',0);
      }
    }
    return;
  }
  const upright = within(i.phase,0x1D92,0x1D96);
  const sites=i.sites.length>1?i.sites:range(p==='blood'?8:13).map((n)=>[
    .19+.62*k.random(n),.17+.66*k.random(n+12), 4+25*k.random(n+30)]);
  for(const [u,v,count] of sites) {
    const r=THREE.MathUtils.clamp(Math.sqrt(count)*.019,.022,.43);
    if(upright) pebble(k,(u-.5)*.64,(1-v)*1.04,0,r*.73,r,.009,'skin');
    else pebble(k,(u+v-1)*.50,.007,(v-u)*.50,r,.009,r*.79,'skin');
  }
}

function scatter(k,i) {
  const p=i.profile;
  const sites=i.sites.length>2?i.sites:range(Math.max(1,Math.min(20,Math.floor(i.widthPx*i.spriteHeightPx*i.coverage/22)))).map(n=>
    [.2+.6*k.random(n),.2+.6*k.random(n+8),6+32*k.random(n+37)]);
  for(const [j,[u,v,size]] of sites.entries()) {
    const x=(u+v-1)*.55,z=(v-u)*.55;
    const w=.022+Math.min(.12,Math.sqrt(size)*.011);
    const y=p==='dropping coins'?(1-v)*.6:0;
    if(p==='wood'||p==='twigs'){
      const begin=[x-w*1.4,y+w*.22,z-w*.48],end=[x+w*1.4,y+w*.22,z+w*(k.random(j)-.38)*1.6];
      if(k.high)k.beam(begin,end,w*.24,'skin',w*.18,8);
      else plank(k,begin,end,w*.22,'skin');
    }
    else if(p==='leaves') pebble(k,x,.012,z,w*.5,.012,w*.34,'skin');
    else if(p==='treasure'||p==='dropping coins') {
      cylinder(k,w*.48,.016,x,y+.021,z,j%4===2?'silver':'skin');
      if(p==='treasure'&&j%3===0) pebble(k,x,.045,z,w*.38,w*.34,w*.37,j%2?'emerald':'redgem');
      if(p==='treasure'&&j%5===0&&size>10) tin(k,x,.018,z,w*1.3,w*.24,w*.76,'brass');
    } else if(p==='refuse'&&j%2) {
      plank(k,[x-w,.014,z],[x+w,.061,z+w],w*.3,j%4===1?'iron':'skin');
    } else pebble(k,x,.016+w*.25,z,w*.65,w*.35,w*.58,'skin');
  }
}

function burial(k,i) {
  const {phase:n,profile:p,sequence:s,widthPx:w,spriteHeightPx:h}=i;
  const stone=i.skin!=='oak', D=1.16;
  const lid=p.includes('lid');
  const segment=w<39||h<29||lid;
  const clipped=segment && (w/h<1.47 || w<28);
  const linked=[0x1C47,0x1C48].includes(n);
  const linkedLid=[0x1C7D,0x1C7E].includes(n);
  const W=linked?.70:linkedLid?.81:clipped?.58:1.16;
  const y=stone?.30:.24, z=0, sideW=.095;
  const wood=stone?'skin':'timber';
  const x=clipped&&!linked&&!linkedLid?(s%2?.29:-.29):0;
  const open=linked||n===0x1C3B||(i.coverage<.73&&h>=31&&w>28)||(n>=0x1C54&&n<=0x1C57);
  if (lid || n>=0x1D21 && p==='body' || n>=0x1D5A && p==='skeleton') {
    k.box(W,.088,D,x,.075,z,wood,.012);
    if(stone) {
      for(const f of [-1,1]) k.box(W*.77,.026,.038,x,.129,z+f*.29,'rimstone',.004);
      if(s%3!==2) k.box(.09,.022,.47,x,.13,z,'relief',.003);
    } else {
      for(const l of range(4)) k.box(.015,.003,D*.995,x+(l-1.5)*W*.2,.121,z,'joints',0);
    }
    return;
  }
  k.box(W,y*.29,D,x,y*.145,z,wood,.012);
  for(const side of [-1,1]){
    k.box(sideW,y*.69,D,x+side*(W-sideW)/2,y*.58,z,wood,.008);
    if(linked ? side===(n===0x1C47?-1:1) : !clipped || side===(s%2?1:-1)) k.box(W-sideW*2,y*.69,sideW,x,y*.58,z+side*(D-sideW)/2,wood,.008);
  }
  const plinth=stone?'rimstone':'basswood';
  for(const side of [-1,1]){
    k.box(.042,.053,D,x+side*(W-.042)/2,y*.68,z,plinth,.004);
    if(linked ? side===(n===0x1C47?-1:1) : !clipped || side===(s%2?1:-1)) k.box(W-.084,.053,.044,x,y*.68,z+side*(D-.044)/2,plinth,.004);
  }
  if(n===0x1C3B) {
    const lidGeometry=new THREE.BoxGeometry(W-.005,.075,D-.004).toNonIndexed();
    lidGeometry.rotateX(1.12);
    k.put(lidGeometry,'timber',[x,y+.47,-.365]);
    k.box(W*.61,.016,D*.59,x,y*.42,z,'bedlinen',.013);
  }
  if(!open && !(stone && [0x1C69,0x1C80,0x1C99,0x1CB0].includes(n))){
    k.box(W-.005,.095,D-.003,x,y+.032,z,wood,.014);
    if(stone) {
      k.box(W*.70,.046,D*.72,x,y+.096,z,'rimstone',.014);
      for(const direction of [-1,1]) k.box(W*.68,.021,.04,x,y+.125,z+direction*.255,'relief',.004);
    } else {
      for(const l of range(4)) k.box(.012,.003,D*.995,x+(l-1.5)*W*.2,y+.081,z,'joints',0);
    }
  }
}

function remains(k,i) {
  const p=i.profile, suspended=i.spriteHeightPx>35;
  if(within(i.phase,0x1C20,0x1C21)||within(i.phase,0x1D8A,0x1D8D)){
    const wrapped=[[0,0],[.071,.02],[.11,.14],[.12,.29],[.20,.55],[.21,.76],[.15,.92],[.086,1.08],[0,1.09]];
    const body=new THREE.LatheGeometry(wrapped.map(([r,h])=>new THREE.Vector2(r,h)),k.high?28:16).toNonIndexed();
    body.rotateX(Math.PI/2);
    k.put(body,'bedlinen',[0,.21,-.53]);
    for(const j of range(7)){
      const radius=[.079,.105,.129,.161,.204,.189,.139][j];
      ring(k,radius,.014,[0,.21,-.47+.146*j],'linen');
    }
    return;
  }
  if(p==='body'&&!suspended){
    k.ball(0,.105,0,.26,.09,.67,'skin');
    k.ball(0,.085,-.57,.13,.07,.14,'bedlinen');
    return;
  }
  if(p==='head' || p==='brain'||p==='heart'||p==='liver'||p==='entrails'||p==='body part'){
    if (p==='entrails') {
      k.rod([[-.16,.04,-.08],[.13,.06,-.13],[.17,.05,.08],[-.16,.045,.1],[.005,.055,.01]],.034,'skin');
    } else {
      k.ball(0,.085,0,.18,.084,.15,'skin');
      if(p==='head') k.ball(0,.064,.13,.12,.05,.08,'rawmeat');
    }
    return;
  }
  if(suspended&&p!=='body'){
    const root=[0,.78,0];
    k.beam([0,1.77,0],[0,1.48,0],.024,'hinge',.024,6);
    ring(k,.058,.012,[0,1.47,0],'iron');
    k.ball(0,1.31,0,.104,.13,.09,'bone');
    bone(k,root,[0,1.22,0],.038);
    for(const sign of [-1,1]){
      bone(k,[sign*.13,1.14,0],[sign*.22,.91,.025],.032);
      bone(k,[sign*.22,.91,.025],[sign*.23,.67,.13],.026);
      bone(k,[sign*.07,.80,0],[sign*.115,.48,sign*.05],.044);
      bone(k,[sign*.115,.48,sign*.05],[sign*.19,.18,.16],.035);
      for(const j of range(4)) {
        const vy=.92+j*.054;
        k.rod([[0,vy,0],[sign*.10,vy+.018,.022],[sign*.15,vy-.025,.112],[sign*.032,vy-.029,.147]],.016,'bone');
      }
    }
    if(p.includes('meat')) k.ball(0,1.02,.04,.13,.20,.07,'rawmeat');
    return;
  }
  if(p==='rib cage'||p==='pelvis bone'||p==='jaw bone'){
    const count=p==='rib cage'?5:1;
    for(const j of range(count)) k.rod([[-.125,.03,j*.064-.12],[-.095,.135,j*.064-.12],[.065,.125,j*.064-.12],
      [.135,.037,j*.064-.12]],p==='jaw bone'?.026:.017,'bone');
    return;
  }
  if(p==='body'&&suspended){
    k.ball(0,.10,0,.135,.08,.28,'rawmeat');
    k.ball(.02,.086,-.34,.076,.065,.085,'skin');
    for(const x of [-.14,.14]) {
      bone(k,[x,.061,-.15],[x*1.3,.052,.061],.024);
      bone(k,[x*.61,.062,.19],[x*.76,.062,.49],.032);
    }
    return;
  }
  if(p==='bone pile'){
    for(const [j,site] of i.sites.entries()){
      const [u,v,size]=site,x=(u+v-1)*.49,z=(v-u)*.49;
      if(size>25&&j===0){
        for(const t of range(4)) k.rod([[x-.09,.025,z+t*.035],[x-.07,.093,z+t*.035],[x+.065,.082,z+t*.035],
          [x+.085,.033,z+t*.035]],.012,'bone');
      } else if(j===1) {
        k.ball(x,.054,z,.055,.056,.054,'bone');
        k.ball(x+.022,.065,z+.044,.011,.015,.013,'shadow');
      } else {
        bone(k,[x-.07,.024,z],[x+.074,.037,z+(k.random(j)-.5)*.16],.017);
      }
    }
    return;
  }
  const count=p==='spine'?8:p==='bone pile'? Math.max(3,Math.min(10,i.sites.length)):p.includes('legs')?2:p==='bone shards'?3:1;
  for(const j of range(count)) {
    const x=(j-(count-1)*.5)*.077;
    const length=p==='spine'?.07:.28+k.random(j)*.20;
    if(i.skin!=='bone') k.ball(x,.052,.04,.043,.051,length*.43,'skin');
    bone(k,[x,.035,-length*.48],[x+.11*(k.random(j+6)-.5),.074,length*.48],.028);
  }
}

function stock(k,i) {
  const p=i.profile,s=i.sequence;
  if(p.includes('hoops')){
    ring(k,.24,.018,[-.10,.03,0],'iron',true);
    ring(k,.23,.017,[.14,.023,0],'iron',true);
    return;
  }
  if(p==='barrel lid'){
    cylinder(k,.34,.045,0,.025,0,'skin');
    for(const x of [-.14,0,.14]) k.box(.01,.003,.61,x,.05,0,'joints',0);
    return;
  }
  if(p.includes('barrel')){
    const upright=p==='unfinished barrel', staves=p==='barrel staves';
    if (upright) cylinder(k,.24,.05,0,.031,0,'skin');
    const count= upright?12:staves?6:Math.min(6,3+i.sites.length);
    for(const j of range(count)){
      const angle=(j+1)*tau/(upright?count:16);
      const x=upright?Math.cos(angle)*.27:(j-2.4)*.077;
      const z=upright?Math.sin(angle)*.27:(k.random(j+10)-.5)*.20;
      const geometry=new THREE.BoxGeometry(.13,.45,.039,1,k.high?4:1,1).toNonIndexed();
      if(k.high){
        const position=geometry.attributes.position;
        for(let v=0;v<position.count;v++){
          const h=position.getY(v)/.225;
          position.setZ(v,position.getZ(v)+.021*(1-h*h));
        }
        geometry.computeVertexNormals();
      }
      if(upright) geometry.rotateY(Math.PI*.5-angle);
      else geometry.rotateX(1.25+ k.random(j+12)*.65).rotateY(k.random(j)*.8-.4);
      k.put(geometry,'skin',[x,upright?.25:.09,z]);
    }
    if(upright) for(const y of [.10,.37]) ring(k,.284,.023,[0,y,0],'iron',true);
    return;
  }
  const single=(!p.endsWith('s')||p==='boards'||p==='logs') && (i.groupSize<3||s%3===0);
  const count=single?1:i.groupSize>=3&&s%3===2?5:3;
  for(const j of range(count)) {
    const x=(j-(count-1)*.5)*.11;
    if(p.includes('ingot')) tin(k,x,0,0,.093,.043,.27);
    else if(p.includes('log')) k.beam([x,.065,-.35],[x,.065,.35],.067,'skin',.067,k.high?12:8);
    else if(p==='boards'||p==='board') k.box(.11,.035,.79,x,.026,0,'skin');
    else if(p.startsWith('oar')) {
      if(p==='oars'){
        k.beam([x,.02,-.12],[x,.82,.13],.015,'skin',.012,8);
        k.box(.111,.23,.038,x,.139,-.092,'skin',.01);
        continue;
      }
      k.beam([x,.034,-.48],[x,.034,.35],.018,'skin',.02,8);
      k.box(.131,.04,.31,x,.034,.41,'skin',.014);
    } else {
      const r=p==='feathers'?.008:.011;
      k.beam([x,.018,-.24],[x,.019,.20],r,'skin',r,k.high?10:6);
      if(p==='feathers'||p.includes('bolt')) {
        k.ball(x,.023,-.12,.021,.009,.136,p==='feathers'?'linen':'skin');
        if(p.includes('bolt')) tin(k,x,.005,.221,.042,.027,.067,'iron');
      }
    }
  }
}

function vessel(k,i) {
  const p=i.profile,s=i.sequence;
  if(p.includes('book')){
    const count=p==='books'?Math.min(4,1+s):1;
    for(const j of range(count)) {
      const stacked=p==='books'&&s>=3;
      const x=(j-(count-1)*.5)*(stacked?.024:.12), y=j*(stacked?.073:.041);
      const open=p==='book of truth'||p==='books'&&s%3===2;
      for(const sign of open?[-1,1]:[0]){
        k.box(.26,.023,.34,x+sign*.133,y+.013,0,'skin',.007);
        k.box(.22,.033,.31,x+sign*.133,y+.037,0,'paper',.005);
        if(!open) k.box(.26,.02,.34,x,y+.061,0,stacked?['skin','bookred','bookgreen','bookblue'][j]:'skin',.006);
        if(open) {
          for(const row of range(5)) k.box(.095+(row%2)*.027,.003,.006,x+sign*.133,y+.055,row*.031-.081,'linework',0);
          k.box(.111,.003,.028,x+sign*.133,y+.055,.103,sign<0?'bookred':'bookblue',0);
        }
      }
    }
  } else if(p==='oil flask'){
    if(s>=4&&s<=6){
      k.beam([0,.085,-.17],[0,.085,.09],.087,'skin',.066,12);
      k.beam([0,.084,.07],[0,.084,.19],.045,'iron',.042,12);
      const flame=new THREE.ConeGeometry(.054,.142,k.high?9:6).toNonIndexed();
      flame.rotateX(Math.PI/2);
      k.put(flame,'flametex',[0,.087,.243]);
      return;
    }
    const r=.143;
    lathe(k,[[0,0],[r*.62,0],[r,.08],[r,.18],[r*.57,.24],[r*.32,.29],[r*.30,.32],[0,.32]],0,0,0);
    cylinder(k,r*.37,.058,0,.325,0,'cork');
    if(s>=3) flames(k,.07,.26,0,.16+s*.012);
  } else if(p.includes('candle')||p==='candelabra'){
    const tall=p==='candelabra';
    lathe(k,[[0,0],[.20,0],[.19,.045],[.058,.09],[.045,tall?.78:.19],[0,tall?.78:.19]],0,0,0,tall?'skin':'brass');
    for(const [j,x] of (tall?[-.25,-.12,0,.12,.25]:[0]).entries()) {
      const height=tall?.66+(2-Math.abs(j-2))*.095:.24;
      if(tall&&x)k.rod([[0,.48,0],[x*.9,height-.12,.025],[x,height,0]],.022,'skin');
      cylinder(k,.03,.12,x,height+.053,0,'wax');
      flames(k,x,height+.112,0,.078);
    }
  } else if(p==='large bag'){
    lathe(k,[[0,0],[.16,.01],[.26,.08],[.27,.19],[.2,.29],[.072,.34],[.11,.40],[0,.39]],0,0,0);
    ring(k,.095,.017,[0,.345,0],'rope',true);
  } else if(p==='bell of courage'){
    lathe(k,[[.19,0],[.20,.02],[.13,.09],[.11,.25],[.068,.32],[0,.34],[0,.30],[.057,.27],
      [.092,.23],[.108,.09],[.17,.015],[.19,0]],0,0,0);
    k.ball(0,.058,0,.039,.064,.04,'hinge');
    ring(k,.069,.018,[0,.386,0],'brass');
  } else {
    for(const x of [-.226,.226]) k.box(.047,.29,.32,x,.147,0,'timber',.009);
    for(const z of [-.145,.145]) k.box(.43,.29,.042,0,.147,z,'timber',.007);
    k.box(.48,.05,.34,0,.027,0,'timber');
    k.box(.47,.052,.35,0,.316,0,'skin');
    for(const x of [-.17,.17]) k.box(.027,.35,.022,x,.178,.178,'brass',.004);
    k.box(.057,.065,.038,0,.232,.18,'iron',.004);
  }
}

function fixture(k,i) {
  const p=i.profile,s=i.sequence, tile=p.includes('table')||p.includes('bench'), stone=p.includes('marble')||p.includes('sandstone');
  if(p.includes('target')||p==='dartboard'){
    if(p==='dartboard'){
      const radius=.35;
      const geometry=new THREE.CylinderGeometry(radius,radius,.09,k.high?34:18).toNonIndexed();
      geometry.rotateX(Math.PI/2);k.put(geometry,'rimwood',[0,.7,0]);
      for(const [n,r] of [.094,.18,.27].entries()) ring(k,r,.018,[0,.7,.058],n===1?'red':'linen');
      if(s%3>0) k.beam([.112,.71,.065],[.142,.76,.245],.011,'iron',.011,6);
    } else {
      k.box(.61,.57,.09,0,.52,.02,'iron');
      for(const [n,w] of [.51,.35,.21,.082].entries()){
        k.box(w,w*.92,.008,0,.52,.07+(n+1)*.005,n%2?'red':'rimstone',0);
      }
    }
    return;
  }
  if(p==='bulletin board'){
    k.box(1.03,.66,.058,0,.64,0,'skin');
    k.box(.78,.41,.011,0,.64,.039,'paper');
    for(const sign of [-1,1]){
      k.box(1.05,.032,.08,0,.64+sign*.30,.035,'brass');
      k.box(.031,.59,.083,sign*.48,.64,.035,'brass');
      k.box(.065,.065,.04,sign*.36,.84,.056,'iron',.008);
    }
    return;
  }
  if(p==='pickpocket dip'||p==='scarecrow'){
    const dummy=p==='pickpocket dip';
    k.beam([0,0,0],[0,1.45,0],.035,'skin');
    k.beam([-.27,1.05,0],[.27,1.08,0],.027,'skin');
    k.ball(0,1.2,.01,.082,.106,.086,'straw');
    k.ball(0,.94,.04,.14,.18,.078,dummy?'bedlinen':'straw');
    for(const x of [-.16,.16]){
      k.beam([x*.55,.83,0],[x,.58,x*.43],.037,'straw',.026,8);
      if(dummy) k.ball(x,.85,.09,.065,.085,.064,'leather');
    }
    if(dummy) ring(k,.105,.016,[0,1.24,0],'rope',true);
    return;
  }
  if(p==='tool kit'||p==='empty tool kit'||p==='tinker tools'||p==='wooden box'||p==='drawer'){
    const tool=p==='tool kit'||p==='tinker tools', box=p!=='tinker tools';
    const y=box?.12:.003;
    if(box){
      k.box(.37,.04,.29,0,.021,0,'skin');
      for(const sign of [-1,1]){
        k.box(.038,.12,.29,sign*.168,.077,0,'skin',.005);
        k.box(.33,.12,.032,0,.077,sign*.127,'skin',.005);
      }
    }
    if(tool) for(const j of range(4)){
      const x=(j-1.5)*.072;
      k.beam([x,y,-.094],[x+.024,y,.11],.013,'iron',.012,7);
      k.box(.029,.033,.067,x+.024,y,.089,j%2?'brass':'skin',.004);
    }
    if(p==='drawer') k.box(.082,.025,.031,0,.085,.15,'brass',.004);
    return;
  }
  if(p==='table leg'){
    const a=[-.30,.01,0], b=[.32,.16,.045];
    k.beam(a,b,.043,'skin',.028,8);
    k.ball(-.29,.035,0,.053,.055,.052,'skin');
    k.box(.13,.076,.075,.25,.143,.045,'skin',.008);
    return;
  }
  const shelf=p==='shelves'||p==='chest of drawers';
  if(shelf){
    for(const sign of [-1,1]) k.box(.062,1.23,.35,sign*.33,.616,0,'skin');
    k.box(.63,1.15,.041,0,.61,-.16,'skin');
    for(const y of [.05,.34,.64,.93,1.22]) {
      k.box(.63,.045,.35,0,y,0,'skin');
      if(p==='chest of drawers'&&y<1) {
        k.box(.61,.047,.046,0,y+.073,.15,'basswood');
        k.box(.57,.063,.024,0,y+.18,-.128,'skin');
        for(const x of [-.27,.27])k.box(.034,.052,.29,x,y+.098,.024,'skin');
      }
    }
    return;
  }
  if(p==='lathe work'){
    for(const z of [-.08,0,.08]){
      k.box(.6,.041,.043,0,.038,z,'skin');
      for(const x of [-.24,.25]) cylinder(k,.029,.062,x,.058,z,'skin');
    }
    return;
  }
  const bench=p.includes('bench'), chair=p==='chair', leg=p.includes('leg');
  const H=bench?.43:p==='stool'?.49:chair?.46:.72;
  const W=chair?.43:p==='stool'?.48:1.16, D=bench?.56:chair?.45:p==='stool'?.44:1.16;
  const edge=tile&&i.groupSize>4 ? s%3 : 0;
  if(!leg) {
    k.box(W,.075,D,0,H,0,'skin',stone?0:.007);
    if(k.high&&stone)for(const sign of [-1,1])
      k.box(W*.94,.014,.022,0,H-.043,sign*(D/2-.022),'rimstone',.004);
    if(!stone) for(const j of range(4)) k.box(.008,.003,D-.01,(j-1.5)*W*.165,H+.039,0,'joints',0);
  }
  const pedestal=stone && edge!==2;
  if (pedestal) {
    const x=edge===1?.25:-.25;
    k.box(.21,H-.06,D*.72,x,(H-.06)/2,0,'skin',.012);
    for(const y of [.04,H-.10])k.box(.27,.060,D*.78,x,y,0,'rimstone',.008);
  } else if ((!stone && edge!==2) || leg) {
    const signs=p==='table leg'?[[-1,1]]:leg||edge===1?[[-1,-1],[-1,1]]:[[-1,-1],[-1,1],[1,-1],[1,1]];
    for(const [u,v] of signs) k.box(.063,H-.033,.063,u*(W/2-.059),(H-.033)/2,v*(D/2-.055),'skin',.006);
  }
  if(chair){
    for(const x of [-.183,.183]) k.box(.044,.49,.045,x,H+.22,-.175,'skin',.005);
    for(const y of [.64,.80,.91])k.box(.35,.06,.052,0,y,-.18,'skin',.006);
  }
}

function ornament(k,i) {
  const p=i.profile;
  if(p==='stone gate'){
    const post=.19, w=1.16, h=1.36;
    for(const x of [-.47,.47]){
      k.box(.30,.12,.39,x,.06,0,'rimstone');
      for(const j of range(4)) k.box(post,.315,.29,x,.24+j*.317,0,'skin',.008);
    }
    for(const sign of [-1,1]){
      for(const j of range(3)){
        const angle=.12+j*.235;
        const x=sign*.46*Math.cos(angle), y=h-.033+.51*Math.sin(angle);
        const geo=new THREE.BoxGeometry(.24,.20,.32).toNonIndexed();
        geo.rotateZ(-sign*angle);
        k.put(geo,j===2?'rimstone':'skin',[x,y,0]);
      }
    }
    k.poly([[-.20,h+.20],[.20,h+.20],[.22,h+.38],[-.22,h+.38]].map(([x,y])=>[x,y]),[],.30,'relief');
    k.box(.19,.25,.37,0,h+.34,0,'rimstone',.017);
  } else if(p==='ankh'){
    const alongX=i.phase>=0x1E5C;
    const sign=i.phase===0x1D98||i.phase===0x1E5C?1:-1;
    const seam=-sign*.58;
    k.move(alongX?0:1);
    const span=k.high?19:11;
    const half=(rx,ry,start,end)=>range(span).map(j=>{
      const angle=start+(end-start)*j/(span-1);
      return [seam+sign*rx*Math.cos(angle),1.04+ry*Math.sin(angle)];
    });
    const silhouette=[...half(.222,.255,-Math.PI/2,Math.PI/2),...half(.132,.156,Math.PI/2,-Math.PI/2)];
    k.poly(silhouette,[],.135,'skin');
    k.box(.088,.684,.145,seam+sign*.044,.342,0,'skin',.008);
    k.box(.449,.142,.139,seam+sign*.2245,.695,0,'skin',.012);
    k.box(.13,.071,.18,seam+sign*.065,.036,0,'rimstone',.008);
    for(const y of [.30,.56]) k.box(.073,.028,.15,seam+sign*.039,y,0,'relief',.005);
  } else if(p==='spike trap'){
    k.box(i.sequence<2?.71:.69,.056,i.sequence<2?.136:.61,0,.026,0,'skin');
    if(i.sequence>=2)for(const x of [-.22,0,.22])for(const z of [-.15,.15])
      k.put(new THREE.ConeGeometry(.052,.10+i.sequence*.075,6).toNonIndexed(),'iron',[x,.099+i.sequence*.035,z]);
  } else if(p.startsWith('mounted ')){
    const fish=p==='mounted fish';
    const w=fish?.41:.25;
    if(fish){
      k.ball(0,.43,0,.41,.24,.076,'skin');
    }else k.poly([[-w,.21],[-w,-.12],[0,-.28],[w,-.12],[w,.21],[0,.30]].map(([x,y])=>[x,y+.41]),[],.067,'skin');
    if(!fish)k.ball(0,.43,.135,w*.58,.15,.126,'fur');
    if(fish){
      k.ball(-.02,.43,.088,.259,.103,.065,'fin');
      k.poly([[.121,.42],[.272,.51],[.272,.34]],[],.032,'fin');
      k.ball(-.164,.455,.147,.019,.017,.018,'ivory');
    } else {
      for(const x of [-.10,.10]){
        k.ball(x,.55,.148,.044,.064,.046,'furtrim');
        if(p==='mounted deer') k.rod([[x,.53,.135],[x*1.7,.72,.11],[x*2.1,.92,.14]],.021,'bone');
      }
      k.ball(0,.39,.255,.093,.065,.09,'hide');
    }
  } else if(p==='stone trigger'||p==='pylon'){
    const d=p==='pylon'?.91:.63;
    for(const j of range(3)) k.box(d*(1-j*.23),.15,d*(1-j*.23),0,.071+j*.15,0,j===1?'rimstone':'skin',.012);
  } else {
    k.ball(0,.28,0,.185,.252,.175,'skin');
    k.box(.22,.09,.23,0,.055,0,'rimstone');
    for(const x of [-.077,.077])k.ball(x,.325,.144,.046,.042,.035,'shadow');
    k.box(.17,.08,.092,0,.137,.145,'rimstone',.012);
  }
}

function plant(k,i) {
  const p=i.profile;
  if(p==='potted cactus'){
    lathe(k,[[0,0],[.15,0],[.19,.18],[.21,.214],[.16,.214],[.15,.18],[0,.18]],0,0,0,'clay');
    cylinder(k,.159,.031,0,.178,0,'earth');
    k.ball(0,.42,0,.09,.29,.087,'skin');
    for(const sign of i.sequence%3===0?[-1]:[-1,1]) k.ball(sign*.089,.37,0,.071,.14,.061,'skin');
    if(i.sequence%2===0)k.ball(.022,.695,0,.052,.037,.053,'petal');
  } else if(p==='tuscany pine') {
    k.beam([0,0,0],[0,1.54,0],.034,'bark',.021,9);
    for(const j of range(8)){
      const radius=Math.sin((8-j)/9*Math.PI*.7)*.27;
      k.ball((k.random(j)-.5)*.093,.26+j*.171,0,radius,.30,radius*.82,'skin',true);
    }
  } else {
    const count=p==='wheat sheaf'?12:Math.min(20,Math.max(3,i.sites.length));
    for(const j of range(count)){
      const x=(k.random(j)-.5)*.56,z=(k.random(j+26)-.5)*.56;
      const h=.13+k.random(j+5)*.31;
      k.beam([x,0,z],[x*.7,h,z*.85],.008,p==='wheat sheaf'?'straw':'skin',.012,6);
      k.ball(x*.69,h+.008,z*.86,.028,.059,.023,p==='morning glory'?'petal':'straw',true);
      if(p==='morning glory')k.ball(x*.84,h*.65,z,.062,.016,.034,'skin',true);
    }
    if(p==='wheat sheaf') ring(k,.13,.014,[0,.14,0],'rope',true);
  }
}

function food(k,i){
  const p=i.profile, fish=p.includes('fish'), spit=p.includes('spit');
  if(spit){
    if(p==='spit'){
      k.beam([0,.026,0],[0,.61,0],.017,'redwood',.012,k.high?12:8);
      k.beam([0,.61,0],[.095,.64,0],.018,'iron',.013,8);
      return;
    }
    k.beam([0,.025,-.51],[0,.041,.53],.02,'iron',.015,8);
  }
  if(fish){
    const head=p.includes('head');
    k.ball(0,.066,head?0:-.063,.106,.054,head?.10:.244,'skin');
    k.ball(.048,.09,head?.026:-.235,.021,.019,.024,'ivory');
    if(!head) k.poly([[-.112,.035],[0,.07],[.112,.035],[.074,0],[-.074,0]],[],.044,'fin');
    if(!head&&p.includes('raw')) for(const y of [-.14,-.055,.035,.12]) k.box(.142,.006,.013,0,.112,y,'ivory');
  } else {
    if(p==='lard'||p.includes('ham')){
      for(const j of range(p.includes('ham')?3:1))k.ball(j*.089-.11,.046,0,.076,.044,.107,'skin');
      return;
    }
    k.ball(0,.13,0,.114,.111,.249,'skin');
    for(const x of [-.10,.10]){
      k.ball(x,.095,.09,.079,.069,.127,'skin');
      const exit=spit?.33:.26;
      bone(k,[x,.064,.135],[x*1.19,.068,exit],.017);
    }
    if(p==='bird'||p==='birds'||p==='chicken') k.ball(0,.18,-.206,.079,.084,.077,'skin');
  }
}

function rigging(k,i) {
  const p=i.profile;
  if(p==='net'){
    const curve=(u,v)=>[u*.47,.84*(1-v)-.24*(1-u*u)*Math.sin(v*Math.PI*.50),.26*Math.cos(u*Math.PI/2)*v];
    const count=8;
    for(const j of range(count+1)){
      const t=j/count;
      k.rod(range(9).map(n=>curve(2*t-1,n/8)),.010,'rope');
      k.rod(range(9).map(n=>curve(n/4-1,t)),.010,'rope');
    }
    for(const j of range(7)){
      const a=curve(j/3-1,1), b=[a[0]+.023*(k.random(j)-.5),a[1]-.068,a[2]+.021];
      k.beam(a,b,.011,'rope',.009,6);
    }
  }else if(p==='winch'){
    for(const s of [-1,1]){
      k.box(.08,.44,.36,s*.29,.23,0,'iron');
      ring(k,.12,.022,[s*.33,.25,0],'brass');
    }
    k.beam([-.31,.23,0],[.33,.23,0],.11,'timber',.11,18);
    k.rod(range(90).map(j=>[j/89*.50-.25,.23+.121*Math.cos(j/89*9*tau),.121*Math.sin(j/89*9*tau)]),.024,'rope');
  }else if(p==='rope'){
    k.rod(range(24).map(j=>[.16*Math.cos(j/23*4*tau),.024+j*.002,.1*Math.sin(j/23*4*tau)]),.023,'rope');
  }else{
    const hook=p==='hook';
    k.rod([[0,.94,0],[0,.59,0],[0,.42,0]],.037,'rope');
    for(const y of [.61,.66,.71,.76])ring(k,.047,.018,[0,y,0],'rope',true);
    if(hook)k.rod([[0,.43,0],[0,.29,0],[.043,.18,0],[.126,.20,0],[.137,.28,0]],.023,'iron');
    else for(const x of p==='pullies'?[-.072,.072]:[0]){
      ring(k,.079,.027,[x,.353,0],'timber');
      k.box(.045,.21,.064,x,.38,.04,'iron');
    }
  }
}

function magic(k,i){
  const p=i.profile;
  if(p==='magical door' && i.coverage>.25 && i.widthPx>12 && i.spriteHeightPx>17){
    for(const x of [-.365,.365]) k.box(.071,1.24,.074,x,.64,0,'crystal');
    k.box(.76,.083,.081,0,1.23,0,'crystal');
    for(const x of [-.19,.19]) k.beam([x,.40,0],[-x,1.10,0],.018,'crystalglow',.018,6);
    return;
  }
  if(p==='light'){
    const crystal=new THREE.OctahedronGeometry(.12,0);
    crystal.scale(.85,1,.42);
    if(k.high) {
      const facet = new THREE.CylinderGeometry(.045,.068,.028,8).toNonIndexed();
      k.put(facet,'brass',[0,.125,0]);
    }
    const color=i.sequence===3||i.sequence===4?'redportal':i.sequence<2?'emerald':'melt';
    k.put(crystal,color,[0,.125,0]);
    k.poly([[-.11,.124],[0,.243],[.11,.124],[0,.007]],
      [[[-.087,.124],[0,.022],[.087,.124],[0,.225]]],.012,'brass');
    return;
  }
  const tall=p==='magical crystal';
  const single=p==='light'||p==='gem'||p==='recall rune'||p==='worldgem bit'||p==='magical door';
  const h=tall?.36:p==='light'?.13:.18;
  const radius=tall?.12:.078;
  const segments=5+i.sequence%3+(k.high?2:0);
  k.put(new THREE.CylinderGeometry(0,radius,h,segments,1).toNonIndexed(),'skin',[0,h*.62,0]);
  k.put(new THREE.CylinderGeometry(radius,0,h*.25,segments).toNonIndexed(),'crystalglow',[0,h*.12,0]);
  if(!single){
    k.put(new THREE.CylinderGeometry(0,.045,.17,5).toNonIndexed(),'crystal',[.09,.089,-.025]);
    k.box(.25,.05,.24,0,.028,0,'rimstone',.012);
  }
}
function orb(k,i){
  k.ball(0,.51,0,.50,.50,.50,'skin');
  if(i.phase===0x1B49||i.phase===0x1BBE) {
    for(const j of range(4)){
      const a=j*.19-.28, r=Math.sqrt(.50**2-a*a);
      ring(k,r,.009,[0,.51+a,0],j%2?'melt':'basalt',true);
    }
  }
}

export const builders={patch,scatter,burial,remains,stock,vessel,fixture,ornament,plant,food,rigging,magic,orb};

export function shape(k,item){
  const p=item.profile, axis=item.axes[0];
  const orient=!(item.form==='scatter'||item.form==='patch'||item.form==='orb');
  k.move(orient&&axis==='z'?1:0);
  builders[item.form](k,item);
}
