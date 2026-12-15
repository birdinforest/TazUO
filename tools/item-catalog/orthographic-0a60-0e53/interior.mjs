import * as THREE from 'three';
import { lathe } from '../orthographic-0652-0a5f/furniture.mjs';

const mix=THREE.MathUtils.lerp;
const tau=2*Math.PI;
const face=item=>item.axes[0]==='z'?1:0;
const clamp=THREE.MathUtils.clamp;

function woodSurface(k,w,d,h,y,role='timber',rows=5){
  const {box,random}=k;
  for(let j=0;j<rows;j++){
    const step=d/rows,z=-d/2+(j+.5)*step;
    box(w,h,step-.008,0,y+(random(j)-.5)*.008,z,role,.013);
  }
}

function webbing(k,w,d,h,center,role){
  const {patch,high}=k;
  const bands=[],n=high?14:6;
  for(let i=0;i<n;i++){
    for(let j=0;j<n;j++){
      const p=(i,j)=>{
        const u=i/n,v=j/n,rim=Math.min(u,1-u,v,1-v);
        const fold=(Math.sin(u*38+v*4)*.012+Math.sin(v*28+u*4)*.009)+Math.sin(u*8.4)*.021;
        return [center[0]+w*(u-.5),h+fold+Math.min(.043,rim*.55),center[2]+d*(v-.5)];
      };
      bands.push([p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)]);
    }
  }
  patch(bands,role);
}

function bed(k,item){
  const {box,beam,ball,rod,move,high}=k,n=item.phase,damage=item.damaged;
  const q=item.quarter;
  const part=q?(n>=0xDB0?[1,2,0,3,0,3][n-0xDB0]??0:(n-0xA70)%4):0;
  const turn=q?(part===1||part===2?1:0):face(item);
  move(turn);
  const w=q?(part===1?.97:.67):1.17,d=q?.91:1.63;
  const h=.43, cloth=item.cloth;
  const head=q?[0,3].includes(part):true, post=q?part!==2:true;
  const clothRole=cloth==='wool'?'bedwool':cloth==='sail'?'sail':'bedlinen';
  box(w,.12,d,0,h-.065,0,'timber',.023);
  box(w-.053,.129,d-.057,0,h+.04,0,'bedlinen',.031);
  if(damage){
    box(w*.73,.046,d*.87,.026,h+.097,.020,clothRole);
  }else webbing(k,w-.037,d-.043,h+.082,[0,0,.006],clothRole);
  const postSize=q?.058:.074;
  const highpost=q?h+1.022:h+.556;
  for(const x of q?[part===1?0:-w*.45]:[-w*.45,w*.45]){
    for(const z of q?[head?-d*.44:d*.45]:[-d*.44,d*.45]){
      if(!post)continue;
      const y=(q||z<0)?highpost:h+.06;
      box(postSize,.23,postSize,x,.115,z,'timber',.008);
      beam([x,.20,z],[x,y,z],postSize*.39,'timber',postSize*.39,high?10:6);
      for(const t of [y*.48,y*.68,y*.89]){
        ball(x,t,z,postSize*.49,.036,postSize*.49,'trim',true,true);
      }
      if(head||q)ball(x,y+.040,z,postSize*.51,.041,postSize*.51,'trim',true,true);
    }
  }
  if(head){
    box(w*.95,.38,.056,0,h+.22,-d*.45,'timber',.021);
    const crown=q?.21:.14;
    move(turn,turn?-d*.45:0,h+.389,turn?0:-d*.45);
    k.poly([[-w*.48,0],[-w*.48,.062],[-w*.34,.105],[-w*.22,.119],[0,crown],[w*.21,.154],[w*.43,.093],[w*.48,.036],[w*.48,0]],
      [],.064,'timber');
    move(turn);
    // Extra carving at the headboard and individual pillows at an exposed corner.
    for(const x of q?[0]:[-.267,.267]){
      box(w*(q?.54:.37),.090,d*.23,x,h+.123,-d*.288,'linen',.027);
      if(high)box(w*(q?.53:.36),.016,.024,x,h+.174,-d*.342,'trim',.006);
    }
  }
  if(item.drape||q){
    const sides=q?[part===2?-1:1]:[-1,1],bands=[];
    for(const side of sides){
      const strips=high?13:6;
      for(let j=0;j<strips;j++){
        const ur=j/strips,vr=(j+1)/strips;
        const p=(u,v)=>[side*(w*.49+Math.sin(u*49)*.021*v),h+.086-v*(.143+Math.sin(u*43)*.023),d*(u-.50)];
        bands.push([p(ur,0),p(vr,0),p(vr,1),p(ur,1)]);
      }
    }
    k.patch(bands,clothRole);
  }
}

export function textiles(k,item){
  const {box,move,high,beam,random,patch}=k;
  if(item.form==='linen'){
    if(item.phase===0xA67)return bed(k,{...item,quarter:false,cloth:'sail',drape:true});
    move(face(item));
    const loose=item.profile==='sheets';
    if(loose){
      const h=clamp(item.spriteHeightPx*.028,.11,1.0),w=clamp(item.widthPx*.041,.38,1.16);
      box(w*.8,h*.79,w*.7,0,h*.415,0,'liner',.041);
      webbing(k,w,w,h*.83,[0,0,0],item.skin);
      for(const x of [-w*.45,w*.45]){
        const seam=[];
        for(let j=0;j<(high?16:7);j++){
          const count=high?16:7;
          const a=(j/count-.5)*w,b=((j+1)/count-.5)*w;
          const va=h*(.19+Math.sin(j*2.3)*.12);
          seam.push([[x,h*.86,a],[x,h*.86,b],[x+Math.sin(j*1.93)*.062,va,b],[x+Math.cos(j*1.93)*.053,va,a]]);
        }
        patch(seam,item.skin);
      }
    }else{
      const w=.37,d=.31;
      for(let j=0;j<3;j++)box(w-j*.012,.022,d-j*.010,0,.019+.022*j,0,'skin',.009);
      if(high)for(const z of [-.132,-.100,.12])beam([-.168,.066,z],[.168,.066,z],.007,'thread',.006,6);
    }
    return;
  }
  const cells=item.cells??[];
  const sparse=cells.length>=3&&cells.length<53;
  const full=!sparse;
  const size=1.16,w=full?size:size/8;
  if(full)box(size,.023,size,0,-.010,0);
  else{
    // Preserve the tile anchor of each clipped corner and fringe component.
    for(const [i,j] of cells){
      box(w+.001,.020,w+.001,(i-3.5)*w,-.009,(j-3.5)*w,'skin',.003);
    }
    const skin=k.parts.skin;
    for(let v=0,j=0;v<skin.position.length;v+=3,j+=2){
      skin.uv[j]=skin.position[v]/size+.5;
      skin.uv[j+1]=.5-skin.position[v+2]/size;
    }
  }
  const type=item.skin.slice(4);
  const pattern=item.profile==='carpet'&&!['brick','olive'].includes(type);
  if(sparse){
    const dirs=[[0,1],[1,0],[0,-1],[-1,0]],occupied=new Set(cells.map(([x,z])=>x+':'+z));
    for(const [x,z] of cells){
      for(let i=0;i<4;i++){
        const [dx,dz]=dirs[i];
        if(occupied.has((x+dx)+':'+(z+dz)))continue;
        if(!pattern)continue;
        const x0=(x-3.5)*w,z0=(z-3.5)*w;
        for(let j=0;j<(high?4:2);j++){
          const t=(j/(high?3:1)-.5)*w*.80;
          beam([x0+dx*w*.49+dz*t,.001,z0+dz*w*.49+dx*t],[x0+dx*w*.76+dz*t,.001,z0+dz*w*.77+dx*t],
            .005,high&&j===2?'thread':'fringe',.004,6);
        }
      }
    }
    return;
  }
  const border=pattern&&item.phase!==0&&item.phase!==1;
  if(border){
    const sides=item.phase%3===2?[0,1]:[item.phase%4];
    for(const turn of sides){
      move(turn);
      box(1.16,.013,.066,0,.006,.536,'fringe',.004);
      box(1.135,.010,.016,0,.012,.492,'thread',.003);
      if(high)for(let j=0;j<26;j++){
        const x=-.558+.045*j,length=.026+random(j)*.020;
        beam([x,.004,.562],[x+.007*(random(j+19)-.5),-.003,.58+length],.005,'fringe',.003,5);
      }
    }
  }
}

export function furniture(k,item){
  if(['bed','ruined bed'].includes(item.profile))return bed(k,item);
  const {box,beam,ball,rod,poly,patch,move,high,random}=k;
  const p=item.profile,n=item.phase,turn=face(item);
  move(turn);
  const damaged=item.damaged;
  if(p==='bookcase'||p==='dusty bookcase'||p==='wooden shelf'){
    const w=.85,d=.29,h=1.61;
    box(w,.082,d,0,h+.024,0,'timber',.015);
    box(w-.039,h,.054,0,h/2,-d*.39,'timber');
    for(const x of [-w*.46,w*.46])box(.077,h+.023,d,x,h/2,0,'timber');
    for(let j=0;j<4;j++){
      const y=.079+j*.473;
      box(w-.063,.069,d+.015,0,y,.006,'timber',.010);
      if(j===3||p==='wooden shelf')continue;
      let x=-w*.365;
      for(let i=0;i<11;i++){
        const bw=.041+random(j*31+i)*.038,bh=.214+random(j*31+i+20)*.157;
        if(x+bw>w*.365)break;
        const color=['bookred','bookgreen','bookblue','leather','bookochre'][(i+j*3+n)%5];
        box(bw,bh,.170,x+bw*.5,y+.037+bh*.50,.054,color,.004);
        if(high){
          const stripe=.014+(i%3)*.004;
          for(const by of [y+.11,y+.037+bh*.83])box(bw*.82,stripe,.008,x+bw*.5,by,.143,'brass',.002);
        }
        x+=bw+.005;
      }
    }
    if(damaged&&high)for(const x of [-.29,.12,.24])beam([x,.14,.13],[x-.08,.289,.22],.010,'thread',.007,6);
    return;
  }
  if(p==='display case'){
    const h=item.glass?.534:.646,w=item.partial?.66:.97,d=item.partial?.56:.79;
    const span=item.partial?.018:.053;
    if(item.glass){
      const narrow=n>=0xA9F&&n<=0xAA5||n===0xAFE||n===0xB04;
      if(narrow){
        const height=n<=0xAA5?.137:h*.27;
        const span=n<=0xAA5?.56:.79;
        beam([-span*.5,height,0],[span*.5,height,0],.022,'brass',.015,high?9:5);
        if(n!==0xAFE&&n!==0xB04){
          beam([0,0,0],[0,height,0],.016,'brass',.014,high?8:5);
          if(n>=0xAA3)beam([0,height,0],[0,height,-span*.53],.021,'brass',.014,high?9:5);
        }
        return;
      }
      const openRails=[0xAFD,0xAFF,0xB03,0xB05,0xB0B,0xB0C,0xB18].includes(n);
      for(const x of [-w/2,w/2]){
        for(const z of [-d/2,d/2])box(span,h,span,x,h/2,z,'brass',.008);
        beam([x,h,-d/2],[x,h,d/2],span*.52,'brass',span*.52);
      }
      for(const z of [-d/2,d/2])beam([-w/2,h,z],[w/2,h,z],span*.55,'brass',span*.50);
      if(!item.partial&&!openRails){
        box(w,.012,d,0,h,0,'clear',0);
        for(const x of [-w/2,w/2])box(.010,h,d,x,h/2,0,'clear',0);
        for(const z of [-d/2,d/2])box(w,h,.010,0,h/2,z,'clear',0);
      }
    }else{
      woodSurface(k,w,d,.081,h-.104);
      for(const x of [-w/2,w/2])box(.066,h,d,x,h/2,0,'timber',.009);
      for(const z of item.partial?[-d/2]:[-d/2,d/2])box(w,h,.059,0,h/2,z,'timber',.009);
      for(const y of [.11,h-.073]){
        box(w+.064,.046,d+.075,0,y,0,'trim',.008);
      }
    }
    return;
  }
  if(p==='water trough'){
    const w=1.02,d=.76,h=.43;
    woodSurface(k,w,d,.087,.044);
    for(const x of [-w/2,w/2])box(.089,h,d+.09,x,h/2,0,'timber');
    for(const z of [-d/2,d/2])box(w,h,.089,0,h/2,z,'timber');
    box(w-.074,.016,d-.082,0,h-.079,0,'water',0);
    for(const x of [-w/2,w/2])box(.105,.054,d+.12,x,h+.020,0,'trim',.008);
    return;
  }
  if(['broken armoire','broken clock','broken dresser','broken furniture'].includes(p)){
    const w=p==='broken clock'?.30:.67,h=p==='broken clock'?1.34:p==='broken armoire'?1.42:.89,d=.37;
    box(.053,h,d,-w*.45,h*.49,0,'timber');
    box(.048,h*.85,d*.74,w*.45,h*.445,-.026,'timber');
    box(w,.067,d,0,h-.073,0,'timber');
    for(const y of [.24,.475,.71].filter(y=>y<h-.12)){
      box(w-.049,.052,d,0,y,0,'timber');
      if(p==='broken dresser')box(w*.85,.131,.081,.021,y+.081,d*.51,'timber');
    }
    if(p==='broken clock'||p==='broken dresser'){
      for(const x of [-w*.31,w*.31])beam([x,h-.07,-d*.35],[x,h+.397,-d*.36],.019,'timber');
      ball(0,h+.187,-d*.35,.193,.239,.027,'brass');
      ball(0,h+.187,-d*.31,.156,.204,.018,'paper');
    }
    return;
  }
  const chair=/chair|throne/.test(p),bench=/bench/.test(p),storage=p==='counter',narrow=p==='foot stool';
  const h=chair?(p==='throne'?.56:.48):bench||narrow?.407:.75;
  const multi=(bench&&n>=0xB5F&&n<0xB91)||p==='table'&&n>=0xB6B;
  const center=multi&&(n%3===0||item.spriteHeightPx<37);
  const w=chair?.52:bench?1.07:narrow?.39:multi?1.07:.87;
  const d=chair?.52:bench?.45:narrow?.39:1.04;
  const bearing=center?.09:h;
  woodSurface(k,w,d,chair?.073:.089,bearing,'timber',chair?3:w>1?6:5);
  if(p==='covered chair'){
    box(w*.91,.522,.071,0,h+.242,-d*.45,'timber');
    webbing(k,w*1.4,d*1.22,h+.093,[0,0,0],'linen');
    const mesh=[];
    for(let i=0;i<(high?18:8);i++){
      const count=high?18:8,u=i/count,v=(i+1)/count;
      mesh.push([[(u-.5)*w*1.2,h+.139,-d*.58],[(v-.5)*w*1.2,h+.149,-d*.58],
        [(v-.5)*w*1.394,.03+random(i)*.15,d*.64],[(u-.5)*w*1.394,.03+random(i+1)*.15,d*.64]]);
    }
    patch(mesh,'linen');
  }
  if(!center){
    for(const x of [-w*.413,w*.413]){
      for(const z of [-d*.409,d*.410]){
        if(damaged&&x>0&&z>0){
          beam([x,bearing-.06,z],[x+.111,bearing*.34,z+.07],.030,'timber');continue;
        }
        beam([x*1.10,.018,z*1.09],[x,bearing-.029,z],chair?.031:.053,'timber',chair?.034:.044,high?9:5);
        if(high)for(const y of [bearing*.25,bearing*.74])ball(x,y,z,.037,.030,.036,'trim',true,true);
      }
    }
  }
  if(chair||bench&&n>=0xB91&&n<=0xB94){
    const back=p==='throne'?1.63:chair?1.19:1.02;
    for(const x of [-w*.444,w*.444]){
      if(damaged)beam([x,.08,-d*.40],[x*.92,back*.80,-d*.36],.031,'timber',.022,high?9:5);
      else beam([x,.08,-d*.40],[x*.95,back,-d*.47],.033,'timber',.028,high?9:5);
      if(high&&!damaged)ball(x,back+.025,-d*.47,.041,.044,.042,'trim',true,true);
    }
    if(p==='throne'){
      box(w*.91,back-h,.087,0,(back+h)/2,-d*.446,'timber',.028);
      box(w*.77,(back-h)*.82,.055,0,(back+h)/2,-d*.37,'velvet',.028);
      box(w*.85,.104,d*.82,0,h+.067,.024,'velvet',.029);
      for(const x of [-w*.47,w*.47])box(.068,.074,d*.805,x,h+.278,.013,'timber',.013);
    }else{
      for(const y of [h+.26,h+.39,back-.067])box(w*.89,.076,.056,0,y,-d*.431,'timber',.010);
      if(!damaged&&/chair/.test(p)&&n>=0xB4E&&n<=0xB55)box(w*.88,.063,d*.89,0,h+.037,0,'wool',.018);
    }
  }else if(storage){
    box(w*.92,h*.79,.073,0,h*.487,d*.407,'timber');
    for(const x of [-w*.46,w*.46])box(.060,h*.77,d*.79,x,h*.447,0,'timber');
    box(w*.94,.042,d*.88,0,.234,.019,'timber');
  }else if(p==='writing table'){
    box(w-.129,.144,d-.133,0,h-.072,0,'timber',.012);
    box(w*.58,.104,.069,0,h-.073,d*.47,'trim',.009);
    rod([[-.041,h-.070,d*.52],[0,h-.094,d*.55],[.041,h-.072,d*.52]],.012,'brass');
  }
}

function medallion(k,item,faceSign){
  const {box,beam,rod,ball,high}=k;
  const name=item.profile.toLowerCase(),z=faceSign*.071,r=.237;
  const line=(points,role='brass',thick=.026)=>rod(points.map(([x,y])=>[x,y,z]),thick,role);
  const org=.595;
  if(item.guild){
    const codes=[[0,1,2],[1,2,0],[2,0,1]][item.phase%3];
    const p=[['flagred','flagblue','flagivory'],['flagpurple','flaggold','flaggreen'],['flagblue','flagblack','flagorange']][item.phase%3];
    for(let j=0;j<3;j++){
      const fill=p[codes[j]],y=org-.133+j*.133;
      if(item.phase%4===1)box(.633,.134,.012,0,y,z,fill,.003);
      else box(.211,.407,.012,(j-1)*.215,org,z,fill,.003);
    }
    const lineColor=item.phase%2?'flagivory':'flaggold';
    for(const sign of [-1,1])beam([sign*.18,org-.093,z*1.12],[sign*.109,org+.114,z*1.12],.018,lineColor,.014);
    return;
  }
  if(/inn|tavern|brew/.test(name)){
    box(.233,.199,.038,-.011,.58,z,'brass',.015);
    line([[.110,.655],[.213,.658],[.201,.549],[.111,.535]],'brass');
    box(.252,.034,.039,0,.692,z,'paper',.007);
  }else if(/ship|sail|customs|fisher/.test(name)){
    line([[-r,.511],[0,.447],[r,.511]]);
    beam([-.003,.489,z],[-.003,.764,z],.020,'brass',.013);
    for(let j=0;j<4;j++)box((.128+j*.027),.039,.022,.075,.713-j*.039,z,'paper',.003);
  }else if(/library|mage|necromancer|theatre|bard/.test(name)){
    for(const s of [-1,1]){
      box(.175,.241,.022,s*.096,.610,z,'paper',.012);
      for(let j=0;j<3;j++)box(.122,.012,.013,s*.098,.55+j*.053,z+faceSign*.015,'linework',.003);
    }
    if(/mage|necromancer/.test(name))
      for(const [x,y] of [[.232,.726],[-.206,.738],[.217,.526]])ball(x,y,z,.023,.025,.012,'brass',true);
  }else if(/tailor|barber/.test(name)){
    for(const s of [-1,1]){
      line([[s*.108,.503],[s*.172,.468],[s*.185,.530],[s*.127,.570],[s*.076,.550]]);
      beam([s*.082,.552,z],[-s*.118,.778,z],.022,'brass',.004);
    }
  }else if(/armor|armour|smith|bow|fletcher|tinker|carpenter|woodworker/.test(name)){
    for(const s of [-1,1]){
      beam([s*.152,.496,z],[-s*.157,.742,z],.025,'brass',.009);
      beam([s*.104,.510,z],[s*.077,.599,z],.017,'steel',.017);
    }
    ball(0,.611,z,.039,.043,.017,'trim',true);
  }else if(/healer|reagent|beekeeper/.test(name)){
    box(.089,.268,.031,0,.604,z,'paper',.011);
    box(.269,.094,.028,0,.604,z,'paper',.011);
  }else if(/baker|provision|butcher|stable/.test(name)){
    for(const x of [-.139,0,.137]){
      ball(x,.625+Math.abs(x)*.51,z,.081,.049,.027,'brass',false,true);
      if(high)box(.033,.021,.014,x,.64+Math.abs(x)*.52,z+.017*faceSign,'paper',.003);
    }
  }else{
    for(let i=0;i<5;i++){
      const a=i*tau/5;
      beam([0,org,z],[Math.sin(a)*.155,org+Math.cos(a)*.148,z],.026,'brass',.005);
    }
    ball(0,org,z,.051,.054,.025,'paper',true);
  }
}

export function signage(k,item){
  const {box,move,beam,rod,poly,high}=k,turn=face(item);
  move(turn);
  if(item.form==='bracket'){
    const metal=item.skin==='iron';
    box(.082,.548,.087,-.44,.331,0,'skin');
    beam([-.44,.566,0],[.49,.567,0],metal?.034:.054,'skin',metal?.018:.045);
    beam([-.43,.145,0],[.335,.546,0],metal?.022:.045,'skin',metal?.014:.032);
    if(metal){
      rod([[-.35,.544,0],[-.22,.669,0],[.071,.671,0],[.143,.557,0],[.032,.524,0]],.022,'skin');
      rod([[.088,.449,0],[.308,.461,0],[.420,.391,0],[.373,.352,0]],.021,'skin');
    }else if(high)for(const y of [.211,.496])k.ball(-.442,y,.059,.029,.030,.019,'steel',true,true);
    return;
  }
  if(item.oval){
    const oval=new THREE.SphereGeometry(1,high?20:12,high?12:8).toNonIndexed();
    oval.scale(.355,.26,.046);k.put(oval,'signface',[0,.59,0]);
    const g=new THREE.TorusGeometry(1,.041,high?8:5,high?24:12).toNonIndexed();
    g.scale(.348,.257,.35);k.put(g,'brass',[0,.59,.027]);
    const reverse=new THREE.TorusGeometry(1,.041,high?8:5,high?24:12).toNonIndexed();
    reverse.scale(.348,.257,.35);k.put(reverse,'brass',[0,.59,-.027]);
  }else{
    const q=[[-.364,.385],[.363,.385],[.374,.779],[.253,.815],[-.265,.812],[-.368,.776]];
    poly(q,[],.088,'signface');
    for(const x of [-.352,.352])box(.031,.412,.096,x,.590,0,'brass',.008);
    for(const y of [.389,.801])box(.716,.033,.099,0,y,0,'brass',.008);
  }
  for(const x of [-.239,.239]){
    beam([x,.831,0],[x,.951,0],.015,'steel',.013,high?9:5);
    if(high)k.ball(x,.812,.053,.022,.024,.017,'brass',true,true);
  }
  for(const s of [1,-1])medallion(k,item,s);
}
