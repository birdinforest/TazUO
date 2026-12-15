import * as THREE from 'three';
import { lathe, household } from '../orthographic-0652-0a5f/furniture.mjs';
import { sceneProp, smallObjects, artwork } from '../orthographic-0a60-0e53/details.mjs';

const tau=2*Math.PI;
const face=item=>item.axes[0]==='z'?1:0;
const clamp=THREE.MathUtils.clamp;

export function ring(k,r,t,x,y,z,role='skin',plane='xz'){
  const g=new THREE.TorusGeometry(r,t,k.high?9:5,k.high?28:14).toNonIndexed();
  if(plane==='xz')g.rotateX(Math.PI/2);
  else if(plane==='yz')g.rotateY(Math.PI/2);
  k.put(g,role,[x,y,z]);
}

export function gem(k,item){
  const {put,ball,high,move,random}=k;
  const n=item.phase,name=item.profile;
  const amount=/gemstones|jewels/.test(name)?n%2===0?7:5:1;
  const role='skin';
  move(face(item));
  for(let j=0;j<amount;j++){
    const angle=j*2.399,r=amount===1?0:Math.sqrt(j/amount)*.202;
    const x=Math.cos(angle)*r,z=Math.sin(angle)*r*.84;
    const cage=/diamond|citrine|emerald/.test(name);
    const count=cage?4+(n+j)%2:high?10:6;
    const radius=amount===1?.096:.043+random(j)*.020;
    const flat=name==='amethyst'||name==='tourmaline';
    const cross=[[0,-.025],[radius*.78,.006],[radius,.039],[radius*.78,flat?.063:.079],[radius*.41,flat?.071:.092],[0,flat?.071:.092]];
    if(high&&cage)cross.splice(3,0,[radius*.936,.052]);
    const jewel=new THREE.LatheGeometry(cross.map(([r,y])=>new THREE.Vector2(r,y)),count).toNonIndexed();
    jewel.scale(cage?1:.89,1,cage?.78:1.13);
    jewel.rotateY((n%4)*.29+j*2.399);
    jewel.computeVertexNormals();
    const tint=amount===1?role:['skin','red','emerald','blue','brass','violet'][j%6];
    put(jewel,tint,[x,.016,z]);
    if(high&&name==='star sapphire'){
      for(const dx of [-1,1])k.beam([dx*.039,.100,0],[-dx*.039,.100,.017],.003,'glint',.003,5);
    }
  }
}

function lid(k,w,d,y,x=0,role='skin'){
  k.box(w,.049,d,x,y,0,role,.012);
}

export function container(k,item){
  const {box,beam,ball,rod,poly,move,high,random}=k;
  const n=item.phase,name=item.profile,turn=face(item);
  move(turn);
  if(name==='barrel tap'){
    lathe(k,[[0,0],[.094,0],[.095,.031],[.064,.041],[.039,.083],[0,.085]],0,0,0,'brass');
    rod([[0,.040,0],[.096,.041,.014],[.147,.019,.021]],.016,'brass');return;
  }
  if(name==='barrel hoops'){
    ring(k,.197,.017,-.09,.025,.025);
    ring(k,.154,.015,.12,.064,.021);return;
  }
  if(/barrel|keg/.test(name)){
    const r=name==='keg'?.228:.371,h=name==='keg'?.58:.85;
    const open=n===0xE77||n===0xE83||name==='apple bobbing barrel';
    const down=n===0x1097||n===0x10F4||n===0x120D||n===0x1217;
    if(down){
      const roll=new THREE.LatheGeometry([[0,0],[r*.77,0],[r*.89,.074],[r,.4],[r*.89,.762],[r*.76,.826],[0,.826]]
        .map(([x,y])=>new THREE.Vector2(x,y)),high?24:12).toNonIndexed();
      roll.rotateX(Math.PI/2);k.put(roll,'skin',[0,r,-h*.50]);
      for(const z of [-h*.32,h*.35])ring(k,r*.94,.025,0,r,z,'iron','xy');
      return;
    }
    const shell=[[0,0],[r*.83,0],[r*.92,.12*h],[r,h*.47],[r*.94,h*.84],[r*.82,h],[r*.72,h],
      [r*.77,h*.84],[r*.84,h*.50],[r*.76,.109],[0,.09]];
    lathe(k,shell,0,0,0);
    for(const u of [.139,.731,.927])ring(k,r*(u>.7?.90:.956),.022,0,h*u,0,'iron');
    if(!open||name==='apple bobbing barrel')lathe(k,[[0,0],[r*.726,0],[r*.731,.037],[0,.037]],0,h-(open?.147:.059),0,open?'water':'endgrain');
    if(name==='apple bobbing barrel'){
      for(let i=0;i<6;i++){
        const a=i*2.399,x=Math.cos(a)*r*.48,z=Math.sin(a)*r*.48;
        ball(x,h-.106,z,.057,.046,.053,'fruit',false,true);
      }
    }
    if(high)for(let i=0;i<14;i++){
      const a=i*tau/14;
      rod([[Math.cos(a)*r*.86,.054,Math.sin(a)*r*.86],[Math.cos(a)*r*1.007,h*.50,Math.sin(a)*r*1.007],
        [Math.cos(a)*r*.851,h-.019,Math.sin(a)*r*.851]],.006,'joints');
    }
    return;
  }
  if(name==='metal chest'){
    const w=.76,r=.249,h=.307;
    box(w,h,r*2,0,h*.5,0,'skin',.029);
    const curve=[[-r,0],[r,0],...Array.from({length:13},(_,i)=> 
      [r*Math.cos(i*Math.PI/12),.184*Math.sin(i*Math.PI/12)])];
    move(turn+1,0,h,0);poly(curve,[],w,'skin');move(turn);
    for(const x of [-.318,.317]){
      rod([[x,.052,r],[x,h,r],[x,h+.135,r*.66],[x,h+.192,0],[x,h+.135,-r*.66],[x,h,-r],[x,.052,-r]],.035,'steel');
      if(high)for(const y of [.072,.174,.274])ball(x,y,r+.030,.020,.021,.013,'silver',true,true);
    }
    box(.104,.112,.031,0,.254,r+.031,'steel',.010);
    box(.017,.034,.019,0,.247,r+.049,'ink',.004);
    return;
  }
  const w=.75,d=.50,h=name==='metal crate'?.54:.409;
  box(w,h,d,0,h/2,0);
  lid(k,w+.034,d+.024,h-.014,0,'skin');
  for(const y of [.058,h-.048]){
    for(const z of [-d*.495,d*.496])box(w,.061,.040,0,y,z,name==='metal crate'?'brass':'trim',.008);
    for(const x of [-w*.48,w*.48])box(.048,.055,d+.025,x,y,0,name==='metal crate'?'brass':'trim',.008);
  }
  if(name==='strong box'||name==='wooden box'){
    box(.103,.103,.039,0,h*.63,d*.505,'brass',.008);
    box(.024,.031,.009,0,h*.62,d*.557,'ink',.005);
  }else{
    for(const x of [-w*.45,w*.45])box(.063,h,.054,x,h*.50,d*.50,'trim');
    if(high)for(let i=1;i<6;i++)box(w*.82,.011,.013,0,h*i/6,d*.51,'joints',.002);
  }
}

export function vessels(k,item){
  const {box,beam,ball,rod,move,high}=k;
  const name=item.profile,potion=name.endsWith('potion');
  move(face(item));
  if(potion||name==='flask'||name==='bottled world'){
    const tall=name==='bottled world',h=tall?.90:name==='flask'?.354:.253,r=tall?.268:.093;
    const points=[[0,0],[r*.68,0],[r,.038],[r,h*.62],[r*.75,h*.73],[r*.44,h*.81],[r*.39,h*.94],
      [r*.56,h*.956],[r*.52,h],[r*.37,h],[r*.29,h*.89],[0,h*.76]];
    lathe(k,points,0,0,0,'skin');
    lathe(k,[[0,.025],[r*.87,.025],[r*.91,h*.55],[0,h*.55]],0,0,0,potion?'fluid':'water');
    lathe(k,[[0,0],[r*.39,0],[r*.37,.035],[0,.035]],0,h-.008,0,'cork');
    if(tall){
      for(const y of [.041,.414,.693])ring(k,r*.97,.019,0,y,0,'bronze');
      ball(0,.342,0,.155,.154,.158,'marble',false);
    }
    return;
  }
  if(/bottle|pitcher/.test(name)){
    return household(k,{...item,profile:name==='empty bottle'?'bottle of liquor':name==='pitcher of water'?'glass pitcher':name});
  }
  const mug=/mug|spittoon/.test(name);
  if(mug){
    const h=.229,r=.127;
    lathe(k,[[0,0],[r*.77,0],[r,.03],[r,h*.80],[r*.98,h],[r*.84,h],[r*.76,h*.25],[0,h*.23]],0,0,0);
    if(!name.includes('spittoon'))rod([[r*.85,.073,0],[r*1.48,.084,0],[r*1.53,.195,0],[r*.85,.210,0]],.025,'skin');
    if(name==='skull mug'){
      for(const x of [-.042,.039])ball(x,.149,.124,.028,.041,.015,'ink',true);
      for(let i=0;i<5;i++)box(.014,.021,.018,(i-2)*.019,.070,.130,'bone',.004);
    }
    return;
  }
  const cylinder=/tub|bucket|jar/.test(name),r=cylinder?/jar/.test(name)?.126:.37:/mortar/.test(name)?.151:.228;
  const h=cylinder?/jar/.test(name)?.295:.367:name==='mortar and pestle'?.172:.099;
  lathe(k,[[0,0],[r*.57,0],[r*.73,h*.13],[r*.93,h*.57],[r,h*.89],[r*.97,h],[r*.87,h],[r*.81,h*.80],[r*.59,h*.27],[0,h*.22]],0,0,0);
  if(/tub|bucket/.test(name)){
    for(const y of [.072,h-.059])ring(k,r*(y/h*.28+.72),.022,0,y,0,'iron');
    if(name==='bucket of water')rod([[-r,.26,0],[-r*.64,h+.176,0],[0,h+.258,0],[r*.64,h+.176,0],[r,.26,0]],.019,'iron');
  }
  if(/water|wash basin|dyeing|alchemy|full jar|half empty/.test(name)){
    const level=name==='half empty jar'?.49:.72;
    lathe(k,[[0,h*level],[r*.79,h*level],[r*.77,h*level+.011],[0,h*level+.011]],0,0,0,name==='dyeing tub'?'fluid':'water');
  }
  if(name.includes('mortar'))beam([-.048,.07,.004],[-.183,.284,.041],.038,'trim',.028,high?12:7);
}

export function bags(k,item){
  const {box,beam,ball,rod,move,high,random}=k,name=item.profile;
  move(face(item));
  const basket=name.includes('basket'),flour=name.endsWith('flour');
  if(basket){
    box(.51,.274,.385,0,.147,0,'skin',.054);
    box(.527,.046,.403,0,.282,0,'trim',.020);
    rod([[-.234,.303,0],[-.164,.459,0],[0,.504,0],[.164,.459,0],[.234,.303,0]],.024,'skin');
    return;
  }
  const r=name==='giant sack'?.373:flour?.222:.122;
  ball(0,r*.77,0,r,r*.82,r*.859,'skin',false);
  ball(0,r*1.56,0,r*.61,r*.36,r*.56,'skin',true);
  ring(k,r*.45,r*.075,0,r*1.47,0,'rope');
  if(name==='open sack of flour'){
    for(let j=0;j<(high?9:5);j++){
      const x=r*(.34+random(j)*.83),z=r*(random(j+11)-.47);
      ball(x,.026,z,r*.28,r*.12,r*.23,'linen',true,true);
    }
  }else{
    rod([[.014,r*1.43,r*.436],[r*.67,r*1.42,r*.519],[r*.51,r*1.34,r*.718]],.011,'rope');
  }
}

export function jewelry(k,item){
  const {box,beam,ball,rod,move,high,random}=k,name=item.profile;
  move(face(item));
  if(name.includes('coin')){
    const count=name.endsWith('coins')?(item.widthPx>22?14:5):1;
    for(let i=0;i<count;i++){
      const a=i*2.399,r=.154*Math.sqrt(i/count),x=Math.cos(a)*r,z=Math.sin(a)*r,y=.016+random(i)*.024*(count>1?1:0);
      lathe(k,[[0,0],[.042,0],[.047,.009],[.045,.014],[0,.014]],x,y,z);
      if(high)ring(k,.036,.003,x,y+.016,z);
    }
    return;
  }
  if(name.includes('key')){
    ring(k,name==='key ring'?.078:.052,.012,-.083,.021,0);
    if(name!=='key ring'){
      beam([-.048,.023,0],[.145,.023,0],.014,'skin',.011,high?8:5);
      box(.039,.023,.054,.095,.018,.023,'skin',.004);
      box(.020,.022,.055,.143,.018,.032,'skin',.003);
    }
    return;
  }
  if(name==='ring'||name==='bracelet'||name==='earrings'){
    const r=name==='bracelet'?.110:.044;
    for(const x of name==='earrings'?[-.061,.062]:[0]){
      ring(k,r,.014,x,.020,0);
      if(name!=='bracelet'||high)ball(x,.036,r,.026,.018,.022,name==='earrings'?'blue':'crystal',true);
    }
    return;
  }
  if(name==='necklace'||name==='string of shells'){
    const r=.169;
    ring(k,r,.0095,0,.021,0,name==='necklace'?'skin':'rope');
    const n=name==='necklace'?1:high?8:5;
    for(let i=0;i<n;i++){
      const a=n===1?0:(i/(n-1)-.5)*Math.PI*1.75;
      ball(Math.sin(a)*r,.027,Math.cos(a)*(r+.016),.028,.035,.042,n===1?'crystal':'skin',false);
    }
    return;
  }
  const amount=name==='shells'?3:1;
  for(let i=0;i<amount;i++){
    const x=(i-(amount-1)/2)*.094;
    ball(x,.052,0,.077,.050,.058,'skin',false);
    if(name==='nautilus'||name==='conch shell'){
      const coil=[];
      for(let j=0;j<=23;j++){
        const a=j/23*tau*1.75,r=.015+.065*j/23;
        coil.push([x+Math.cos(a)*r,.104-Math.abs(Math.sin(a))*.013,Math.sin(a)*r]);
      }
      rod(coil,.012,'trim');
    }else if(high)for(const dx of [-.044,0,.044])beam([x,.082,-.045],[x+dx,.087,.047],.006,'trim',.004,6);
  }
}

export function music(k,item){
  const {box,beam,ball,rod,move,high}=k,name=item.profile,n=item.phase;
  move(face(item));
  if(name==='drum'||name==='tambourine'){
    const d=name==='drum',r=d?.183:.129,h=d?.237:.054;
    lathe(k,[[0,0],[r*.87,0],[r,.032],[r,h-.023],[r*.97,h],[0,h]],0,0,0,'timber');
    for(const y of [.025,h-.020])ring(k,r*.99,.014,0,y,0,'trim');
    lathe(k,[[0,0],[r*.88,0],[r*.91,.013],[0,.013]],0,h,0,'linen');
    for(let i=0;i<(high?12:8);i++){
      const a=i*tau/(high?12:8);
      if(d)beam([Math.cos(a)*r,h*.124,Math.sin(a)*r],[Math.cos(a+.23)*r,h*.871,Math.sin(a+.23)*r],.006,'rope',.006,6);
      else ball(Math.cos(a)*r,.030,Math.sin(a)*r,.019,.010,.020,'brass',true,true);
    }
    return;
  }
  if(name.includes('harp')){
    const scale=name.startsWith('standing')?1.37:.71;
    const rail=[[-scale*.27,0,0],[-scale*.30,scale*.322,0],[-scale*.283,scale*.871,0],[-scale*.22,scale*.96,0],
      [-scale*.07,scale*.894,0],[scale*.060,scale*.941,0],[scale*.275,scale*.979,0],[scale*.302,scale*.863,0],
      [scale*.21,scale*.522,0],[scale*.088,scale*.233,0],[-scale*.27,0,0]];
    rod(rail,scale*.037,'timber');
    const strings=high?19:11;
    for(let i=0;i<strings;i++){
      const u=i/(strings-1),x=scale*(-.215+.447*u);
      beam([x,scale*(.897+.063*u-.037*Math.sin(u*Math.PI)),.011],
        [x,scale*(.047+.452*u**1.825),.011],.004,'string',.004,5);
    }
    for(const x of [-scale*.214,scale*.260])ball(x,scale*.939,.006,scale*.052,scale*.055,scale*.047,'trim',true,true);
    return;
  }
  if(name==='lute'){
    ball(-.081,.065,0,.179,.065,.128,'timber',false);
    ball(-.102,.118,0,.053,.011,.050,'ink',false,true);
    beam([.058,.047,0],[.276,.083,0],.026,'timber',.021);
    for(const z of [-.012,.002,.016])beam([-.187,.127,z],[.291,.112,z],.003,'string',.003,high?6:4);
    return;
  }
  if(name==='sheet music'){
    box(.293,.014,.262,0,.014,0,'paper',.009);
    for(let j=0;j<(high?9:5);j++)box(.223,.005,.004,0,.024,(j-4)*.020,'ink',.002);
    return;
  }
  for(const x of [-.144,.144])beam([0,.218,0],[x,.021,.123],.019,'timber',.015,high?9:6);
  beam([0,.015,-.144],[0,.299,0],.023,'timber',.021,high?9:6);
  beam([0,.181,0],[0,1.04,0],.024,'timber',.020,high?10:6);
  box(.388,.248,.051,0,1.12,0,'timber',.018);
  box(.406,.030,.071,0,1.009,.019,'trim',.007);
  if(n%4<2)box(.335,.215,.012,0,1.115,.033,'paper',.003);
}

export function clothObjects(k,item){
  const {box,beam,ball,rod,move,patch,high,random}=k,n=item.phase,name=item.profile;
  move(face(item));
  if(name==='tapestry'||name==='stretched hide'){
    const w=clamp(item.widthPx*.031,.62,1.18),h=clamp(item.spriteHeightPx*.037,.78,2.45);
    const hide=name==='stretched hide',samples=high?19:9,bands=[];
    const p=(u,v)=>{
      const side=(u-.5),soft=hide?1-.127*Math.cos(v*tau*2):1;
      const x=side*w*soft,y=h*v+(!hide?Math.sin(u*35)*.026*(1-v):.095*side*Math.cos(v*7)),z=.039*Math.sin(u*34+.542*v)*(1-v*.64);
      return [x,y,z];
    };
    for(let i=0;i<samples;i++){
      for(let j=0;j<5;j++){
        const a=i/samples,b=(i+1)/samples,c=j/5,d=(j+1)/5;
        bands.push([p(a,c),p(b,c),p(b,d),p(a,d)]);
      }
    }
    patch(bands,hide?'hide':'skin');
    for(const y of hide?[.021,h]:[h+.019])beam([-w*.54,y,0],[w*.54,y,0],.030,'timber',.023,high?9:6);
    if(hide){
      for(const x of [-w*.61,w*.61]){
        beam([x,0,0],[x,h+.04,0],.031,'timber',.024,high?9:6);
        for(let i=0;i<7;i++)beam([x,h*i/7,0],[x*.770,h*(i+.38)/7,.023],.012,'rope',.010,high?7:5);
      }
    }else{
      for(let j=0;j<(high?18:8);j++){
        const count=high?18:8,x=w*(j/(count-1)-.5);
        beam([x,.032,.028],[x+.012,-.056-random(j)*.036,.026],.010,'trim',.007,high?7:5);
      }
    }
    return;
  }
  if(name==='bolt of cloth'){
    beam([0,0,0],[0,.573,0],.075,'skin',.070,high?19:10);
    beam([0,-.019,0],[0,.604,0],.023,'timber',.020,high?12:7);
    box(.031,.510,.138,.041,.265,.027,'skin',.009);
    if(high)for(const y of [.089,.184,.284,.387,.483])ring(k,.076,.005,0,y,0,'linen');
    return;
  }
  if(name==='hammock'){
    const panels=[],count=high?14:7,w=.98,d=1.72;
    const p=(u,v)=>[(u-.50)*w,.35+.68*(v-.50)**2+.28*(u-.50)**2,(v-.50)*d];
    for(let i=0;i<count;i++)for(let j=0;j<6;j++)panels.push([p(i/count,j/6),p((i+1)/count,j/6),p((i+1)/count,(j+1)/6),p(i/count,(j+1)/6)]);
    patch(panels);
    for(const s of [-1,1])for(let i=0;i<7;i++){
      const x=(i/6-.5)*w;
      beam([x,.523,s*d*.5],[0,.53,s*d*.779],.008,'rope',.006,high?8:5);
    }
    return;
  }
  if(name==='straw pillow'){
    ball(0,.090,0,.251,.099,.141,'skin',false);
    ring(k,.141,.007,0,.090,0,'trim');
    return;
  }
  const w=name==='fur'?.98:1.16,d=name==='clean bandage'?.115:1.16;
  const count=name.includes('mat')?(high?20:9):high?6:4;
  for(let i=0;i<count;i++){
    const x=(i+.5)*w/count-w/2;
    box(w/count-.004,.026+(name==='fur'?random(i)*.01:.004),d-(name==='fur'?(i%3)*.057:.003),
      x,.011,(random(i)-.5)*.012,'skin',.006);
  }
  if(high)for(const z of [-d*.47,d*.47])beam([-w*.50,.035,z],[w*.50,.035,z],.009,'thread',.007,6);
}

export function paperOrArt(k,item){
  if(item.form==='frame')return artwork(k,item);
  if(item.profile==='book')return sceneProp(k,item);
  return smallObjects(k,item);
}
