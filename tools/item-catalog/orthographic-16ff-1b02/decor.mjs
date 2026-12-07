import * as THREE from 'three';
import { lathe } from '../orthographic-0652-0a5f/furniture.mjs';
import { props as smallProp } from '../orthographic-0652-0a5f/props.mjs';
import { monuments, symbols } from '../orthographic-0e54-126f/dungeon.mjs';
import { container, jewelry, ring } from '../orthographic-0e54-126f/decor.mjs';
import { sceneProp } from '../orthographic-0a60-0e53/details.mjs';
import { plants } from '../orthographic-0a60-0e53/plants.mjs';
import { display } from '../orthographic-1270-16fe/props.mjs';
import { stonework } from '../orthographic-1270-16fe/objects.mjs';
import { hanging } from '../orthographic-1270-16fe/surfaces.mjs';

const tau=2*Math.PI;
const face=item=>item.axes[0]==='z'?1:0;
const clamp=THREE.MathUtils.clamp;
const mix=THREE.MathUtils.lerp;

export function labels(k,item){
  const {box,poly,beam,move,high,ball}=k,n=item.phase;
  const diamond=n===0x196D||n===0x196E, label=item.spriteHeightPx<22;
  move(face(item));
  const w=.71,h=label?.22:.71,z=.049;
  if(diamond){
    poly([[0,.00],[w*.50,h*.50],[0,h],[-w*.50,h*.50]],[],.068,'label');
    beam([-.289,h*.49,z],[.287,h*.49,z],.012,'trim',.010);
  }else{
    box(w,h,.060,0,h*.50,0,'label',.010);
    if(!label)for(const x of [-w*.472,w*.472])box(.018,h,.079,x,h*.5,0,'trim',.004);
  }
  if(high&&n<0x1970)for(const x of [-.236,.237])ball(x,h*.09,.050,.012,.012,.009,'brass',true,true);
}

export function textile(k,item){
  const {box,move,beam,ball,high,random}=k,p=item.profile,n=item.phase;
  if(p==='tapestry of virtue'){
    return hanging(k,{...item,profile:'banner',style:'border',skin:'bannercloth',hanger:false,narrow:false});
  }
  move(face(item));
  const torn=p==='cut cloth',folded=p==='folded cloth',w=folded?.418:.541,d=folded?.267:.517;
  if(!folded){
    box(w,.041,d,0,.032,0,'linen',.014);
    for(const z of [-d*.441,d*.441]){
      box(w*.841,.012,.042,0,.061,z,'fabricEdge',.005);
    }
    if(torn){
      box(.138,.116,.231,.224,.051,.016,'linen',.014);
      box(.047,.054,.365,-.214,.044,.011,'fabricEdge',.009);
    }else box(w*.46,.098,d*.719,-.139,.065,0,'linen',.023);
  }else{
    for(let j=0;j<3;j++)box(w-.017*j,.034,d-.010*j,0,.022+j*.031,0,'linen',.013);
  }
  if(high)for(let j=0;j<7;j++){
    const x=(j-3)*w*.117;
    ball(x,folded?.092:.062,d*.458,.015,.008,.013,'thread',true,true);
  }
}

export function fruit(k,item){
  const {box,poly,beam,ball,rod,move,random,high}=k,p=item.profile,n=item.phase;
  move(face(item));
  if(p==='donuts'){
    for(let j=0;j<4;j++){
      const a=j*tau/4;
      ring(k,.054,.023,Math.cos(a)*.102,.027,Math.sin(a)*.095,'bread');
      if(high)ring(k,.056,.011,Math.cos(a)*.102,.052,Math.sin(a)*.095,'sugar');
    }
    return;
  }
  if(p.startsWith('banana')){
    const count=p.endsWith('s')?4:n<=0x171E?2:1;
    for(let i=0;i<count;i++){
      const x=(i-(count-1)*.5)*.048;
      const tips=[[-.144+x,.029,-.059],[-.096+x,.069,-.012],[-.036+x,.066,.033],[.034+x,.039,.037],[.115+x,.024,.009]];
      rod(tips,.029,'yellowfruit');
      for(const v of [tips[0],tips.at(-1)])ball(...v,.018,.019,.016,'stem',true,true);
    }
    return;
  }
  if(p==='coconut'){
    const slice=n===0x1723||n===0x1724||n===0x1725;
    const count=n===0x1725?2:1;
    for(let i=0;i<count;i++){
      const x=(i-(count-1)*.5)*.117,r=.077;
      if(slice){
        lathe(k,[[0,0],[r*.62,0],[r,.036],[r*.98,.058],[r*.91,.063],[r*.84,.058],[r*.72,.043],[0,.034]],x,0,0,'bark');
        lathe(k,[[r*.702,.027],[r*.813,.044],[r*.839,.059],[r*.538,.054],[r*.342,.040]],x,0,0,'ivory');
      }else ball(x,.070,0,.086,.071,.074,'bark',false);
      if(high)ball(x+.027,.039,.069,.011,.008,.010,'joints',true,true);
    }
    return;
  }
  if(p==='bunch of dates'){
    for(let i=0;i<(high?15:9);i++){
      const a=i*2.399,r=Math.sqrt(i/15)*.091;
      ball(Math.cos(a)*r,.036+.027*random(i),Math.sin(a)*r,.025,.031,.024,'skin',true);
    }
    beam([0,.084,0],[.047,.111,.057],.010,'stem',.005,high?7:5);
    return;
  }
  const count=/(lemons|limes)/.test(p)?3:1;
  for(let i=0;i<count;i++){
    const x=(i-1)*.086,z=(i%2)*.072;
    const r=.058+(p==='peach'?.024:p==='pear'?.017:0);
    ball(x,r*.90,z,r,p==='pear'?r*1.17:r*.91,r*.89,'skin',false);
    if(p==='pear')ball(x,r*1.91,z,r*.53,r*.632,r*.54,'skin',false);
    if(p==='lemon'||p==='lemons'){for(const x0 of [x-r*.84,x+r*.83])ball(x0,r*.90,z,.025,.020,.019,'skin',true);}
    if(high||p==='pear')beam([x,r*(p==='pear'?2.37:1.73),z],[x+.021,r*(p==='pear'?2.89:2.24),z+.013],.009,'stem',.006,high?8:5);
  }
}

function skull(k,x,y,z,r,dragon=false){
  const {ball,beam,box,rod,high}=k;
  ball(x,y+r*.81,z,r*.76,r*.66,r*.743,'bone',false);
  ball(x,y+r*.445,z+r*.526,r*.558,r*.318,r*.46,'bone',true);
  for(const s of [-1,1]){
    ball(x+s*r*.373,y+r*.85,z+r*.648,r*.215,r*.187,r*.159,'ink',true);
    if(dragon){
      rod([[x+s*r*.516,y+r*1.07,z-r*.145],[x+s*r*.765,y+r*1.42,z-r*.47],[x+s*r*.74,y+r*1.64,z-r*.766]],.038,'bone');
      beam([x+s*r*.49,y+r*.96,z+r*.52],[x+s*r*.42,y+r*.655,z+r*1.05],.030,'ivory',.010,high?10:5);
    }
  }
  ball(x,y+r*.569,z+r*.854,r*.16,r*.131,r*.089,'ink',true,true);
  if(high)for(let j=0;j<5;j++){
    box(r*.134,r*.202,r*.119,x+(j-2)*r*.174,y+r*.30,z+r*.854,'ivory',.004);
  }
}

function chain(k,h,offset=0,x=0,z=0){
  for(let i=0;i<8;i++){
    ring(k,.042,.009,x+Math.sin(i*.57)*.018+offset,h-i*.088,z,'steel',i%2?'xy':'yz');
  }
}

export function masonry(k,item){
  const {box,beam,ball,poly,move,rod,high,random}=k,p=item.profile,n=item.phase;
  move(face(item));
  if(p==='skull'||p==='pile of skulls'||p==='dragon skull'){
    const dragon=p==='dragon skull',count=p==='pile of skulls'?(n%3===0?9:6):1;
    for(let j=0;j<count;j++){
      const a=j*2.399,r=.278*Math.sqrt(j/count);
      const x=Math.cos(a)*r,z=Math.sin(a)*r;
      skull(k,x,random(j)*.053,z,dragon?.234:count===1?.102:.077,dragon);
    }
    return;
  }
  if(p==='skeleton'){
    chain(k,1.761+(n%2)*.05,-.057);
    const bones=n>=0x1A07&&n<=0x1A0A;
    if(bones){return monuments(k,{...item,profile:'bones'});}
    skull(k,-.057,1.004,0,.092);
    const y=.983,bend=n%2?.046:-.029;
    rod([[-.052,y,0],[.004,.767,.036],[bend,.493,.052]],.024,'bone');
    for(const x of [-.112,.112]){
      for(let i=0;i<5;i++){
        const h=.867-i*.056;
        rod([[0,h,.029],[x,h-.022,.080],[x*.77,h-.041,.154]],.013,'bone');
      }
      beam([x*.72,.861,.032],[x*1.29,.618,.039],.027,'bone',.018,high?10:6);
      beam([x*1.29,.618,.039],[x*1.46,.487,.112],.017,'bone',.013,high?9:5);
      beam([x*.66+bend,.531,.044],[x*1.022+bend,.306,.108],.027,'bone',.024,high?10:6);
      beam([x*1.022+bend,.306,.108],[x*1.176+bend,.084,.152],.020,'bone',.016,high?9:5);
    }
    return;
  }
  if(p==='serpent crest'||p==='serpent statue'){
    const seal=p==='serpent crest';
    if(seal){
      const g=new THREE.SphereGeometry(1,high?20:12,high?13:8).toNonIndexed();
      g.scale(.351,.42,.057);k.put(g,'skin',[0,.413,0]);
      ring(k,.327,.017,0,.414,.061,'brass','xy');
      rod([[-.084,.183,.086],[.154,.267,.087],[.056,.414,.087],[-.119,.459,.088],[-.114,.628,.087],[.134,.680,.090]],.034,'redgem');
      return;
    }
    const points=[];
    for(let j=0;j<=32;j++){
      const t=j/32,a=t*tau*1.20,r=.348-.211*t;
      points.push([Math.cos(a)*r,.067+.106*t,Math.sin(a)*r]);
    }
    rod(points,.074,'skin');
    const last=points.at(-1);
    rod([last,[last[0]-.060,.411,last[2]],[last[0]-.076,.557,last[2]+.027],[last[0]+.011,.724,last[2]+.103]],.066,'skin');
    ball(last[0]+.073,.713,last[2]+.133,.105,.064,.076,'skin',true);
    return;
  }
  if(p==='sarcophagus'){
    const stand=n>=0x19BF;
    const w=stand?.48:.494,d=stand?.066:1.136,h=stand?1.39:.269;
    if(stand){
      const q=[];
      for(let i=0;i<=12;i++){const a=i*Math.PI/12;q.push([Math.cos(a)*w*.50,h-.205+Math.sin(a)*.193]);}
      poly([[-w*.5,.005],[w*.5,.006],...q],[],.068,'skin');
      for(const x of [-w*.41,w*.41])box(.035,h*.82,.039,x,h*.458,.043,'rimstone',.009);
      box(w*.43,h*.57,.026,0,h*.49,.052,'panel',.027);
      ring(k,.093,.012,0,h*.716,.072,'brass','xy');
      for(let i=0;i<(high?8:5);i++)box(w*.34,.013,.015,0,.223+i*.069,.075,'engraving',.003);
    }else{
      const frame=[[-w*.34,0],[w*.34,0],[w*.48,h*.75],[w*.31,h],[-w*.31,h],[-w*.48,h*.75]];
      poly(frame,[],d,'skin');
      box(w*.701,.041,d*.81,0,h+.018,0,'rimstone',.018);
      for(const z of [-d*.304,.031,d*.284]){
        box(w*.639,.030,.212,0,h+.050,z,'panel',.013);
        if(high)ring(k,.075,.009,0,h+.069,z,'brass','xz');
      }
    }
    return;
  }
  if(p==='mongbat'){
    // Decorative fantasy gargoyle with angular wings and a hand-carved plinth.
    box(.46,.129,.459,0,.064,0,'skin',.020);
    box(.385,.057,.389,0,.146,0,'rimstone',.010);
    ball(0,.383,.018,.137,.198,.108,'skin',true);
    ball(0,.573,.039,.108,.113,.092,'skin',true);
    for(const s of [-1,1]){
      poly([[s*.062,.321],[s*.321,.83],[s*.518,.690],[s*.468,.515],[s*.384,.553],[s*.204,.314]],[],.053,'skin');
      beam([s*.068,.332,.035],[s*.311,.782,.036],.026,'rimstone',.021);
      beam([s*.064,.612,.041],[s*.111,.743,.043],.026,'skin',.004,high?9:5);
      if(high)ball(s*.036,.590,.115,.018,.016,.012,'amber',true,true);
    }
    return;
  }
  if(p==='obelisk tip'){
    const g=new THREE.ConeGeometry(.245,.401,4,1).toNonIndexed();
    g.rotateY(Math.PI/4);k.put(g,'skin',[0,.200,0]);
    if(high)for(const x of [-.141,.142])beam([x,.048,.155],[x*.34,.249,.063],.012,'rimstone',.008,6);
    return;
  }
  if(p==='plaque'){
    box(.595,.226,.074,0,.149,0,'brass',.018);
    for(const y of [.064,.226])box(.583,.014,.012,0,y,.047,'rimstone',.003);
    for(let i=0;i<4;i++)box(.337,.010,.012,-.017,.105+i*.027,.051,'engraving',.001);
    return;
  }
  if(p==='sword in the stone'){
    for(let i=0;i<4;i++){
      const a=i*2.399,r=.197*Math.sqrt(i/4);
      ball(Math.cos(a)*r,.082,Math.sin(a)*r,.138,.106,.123,'skin',true);
    }
    beam([0,.112,0],[.034,.628,0],.025,'steel',.021,high?10:6);
    beam([-.104,.567,0],[.153,.585,0],.018,'brass',.017);
    beam([.034,.581,0],[.041,.743,0],.021,'leather',.018,high?10:6);
    ball(.041,.751,0,.031,.033,.031,'brass',true);
    return;
  }
  return stonework(k,{...item,profile:'statue',style:'figure',phase:n});
}

function gemCluster(k,item,mode){
  const {ball,beam,move,random,high}=k,n=item.phase,p=item.profile;
  const gate=mode==='gate',single=mode==='token';
  if(gate){
    k.box(.652,.096,.641,0,.044,0,'basalt',.061);
    for(let i=0;i<5;i++){
      const a=i*tau/5,x=Math.cos(a)*.258,z=Math.sin(a)*.264;
      beam([x,.059,z],[x*.81,.274,z*.81],.046,'brass',.018,high?10:7);
    }
  }
  const count=single?1:gate?4:7;
  for(let i=0;i<count;i++){
    const a=i*2.399,r=.259*Math.sqrt(i/count)*(gate?.85:1),x=Math.cos(a)*r,z=Math.sin(a)*r;
    const w=single?.066:gate?(i===0?.166:.084):i===0?.099:.057, h=single?.166:gate?(i===0?.724:.348):.127+random(i+19)*.267;
    const y=gate?.094:0;
    const crown=[[0,0],[w*.82,0],[w,h*.71],[w*.81,h*.87],[w*.28,h],[0,h]];
    lathe(k,crown,x,y,z,gate?(p==='emerald gate'?'greengem':p==='ruby gate'?'redgem':'bluegem'):p==='crystals'?'redgem':'skin');
    if(high)beam([x+w*.64,y+h*.24,z],[x+w*.58,y+h*.81,z+.019],.009,'gemfacet',.004,6);
  }
}

export function magic(k,item){
  const {box,ball,beam,rod,move,random,high}=k,p=item.profile,n=item.phase;
  move(face(item));
  if(p==='planet'){
    ball(0,.562,0,.557,.564,.161,'moon');
    return;
  }
  if(p==='light bulb'){
    beam([0,.017,0],[0,.273,0],.032,n%2?'lampglass':'glass',.031,high?17:9);
    for(const y of [.016,.282])beam([0,y-.021,0],[0,y+.021,0],.034,'iron',.034,high?14:8);
    return;
  }
  if(p==='magic splash'||p==='moongate'){
    const splash=p==='magic splash',i=splash?n-0x1A84:(n-0x1AE5)%14,blue=n>=0x1AF3||splash;
    const height=splash?.202:i%9>=6?1.081:.124+.073*(i%9),r=splash?.41:i%9>=6?.282:.142+.039*(i%9);
    const role=blue?'blueportal':'redportal',dots=high?29:17;
    if(splash||i%9<7){
      for(let j=0;j<dots;j++){
        const a=j*2.399,d=Math.sqrt(j/dots)*r,x=Math.cos(a)*d,z=Math.sin(a)*d*.72;
        ball(x,.011+random(j+n)*height,z,.021,.016,.024,role,true,true);
      }
      if(!splash)ball(0,.046,0,r*.87,.041,r*.66,role,false);
    }else{
      ball(0,height*.514,0,r,height*.512,r*.35,role,false);
      ball(0,height*.522,0,r*.68,height*.404,r*.37,'portalcore',false);
    }
    return;
  }
  if(p==='quest egg'){
    ball(0,.154,0,.119,.155,.113,'skin',false);
    for(let j=0;j<6;j++){
      const a=j*tau/6;beam([Math.cos(a)*.061,.205,Math.sin(a)*.063],[Math.cos(a)*.084,.084,Math.sin(a)*.093],.011,'violet',.007,high?7:5);
    }
    return;
  }
  if(p.includes('gate'))return gemCluster(k,item,'gate');
  if(['void crystal','virtue stone','breath of air','tongue of flame','heart of earth','tear of the seas'].includes(p)){
    gemCluster(k,item,'token');
    if(n>=0x188C||p!=='void crystal')ring(k,.088,.012,0,.103,.019,'metalaccent','xy');
    return;
  }
  return gemCluster(k,item,'cluster');
}

export function botanical(k,item){
  const {box,ball,beam,move,rod,high,random}=k,p=item.profile,n=item.phase;
  move(face(item));
  if(p==='nest'||p==='nest with eggs'||p==='winnoning basket'){
    const r=p==='winnoning basket'?.223:.158,rows=high?7:5;
    for(let j=0;j<rows;j++){
      const y=.024+.011*j;
      ring(k,r*(.77+.045*j),.013,0,y,0,'skin');
    }
    box(r*1.37,.036,r*1.38,0,.018,0,'timber',.012);
    if(p==='nest with eggs')for(const x of [-.078,.064])ball(x,.068,.022,.047,.056,.042,'ivory',false);
    return;
  }
  if(p==='spilled flour'){
    const count=high?29:17;
    for(let i=0;i<count;i++){
      const a=i*2.399,r=.30*Math.sqrt(i/count);
      ball(Math.cos(a)*r,.008+random(i)*.018,Math.sin(a)*r*.79,.025,.008,.028,'linen',true,true);
    }
    return;
  }
  if(p==='hollow stump'){
    lathe(k,[[0,0],[.224,0],[.217,.061],[.176,.174],[.172,.344],[.164,.381],[.137,.388],[.125,.340],[.114,.064],[0,.055]],0,0,0,'bark');
    for(let j=0;j<5;j++){
      const a=j*tau/5;
      beam([Math.cos(a)*.149,.167,Math.sin(a)*.149],[Math.cos(a)*.278,.012,Math.sin(a)*.278],.033,'bark',.009,high?8:5);
    }
    if(high)ring(k,.156,.016,0,.365,0,'endgrain');
    return;
  }
  if(p==='mushroom')return plants(k,{...item,profile:'mushroom',kind:p,skin:'mushroom'});
  if(p==='rose'){
    const h=.347;
    beam([-.086,.021,-.057],[.066,h,.010],.011,'leaf',.008,high?9:5);
    for(let i=0;i<5;i++){
      const a=i*tau/5;
      ball(.066+Math.cos(a)*.033,h+.013,Math.sin(a)*.032,.032,.043,.036,'rose',true);
    }
    for(const x of [-.071,.074])ball(x,.169,.046,.048,.015,.024,'leaf',true);
    return;
  }
  if(/root|bulb/.test(p)){
    const h=.149+(n%2)*.057;
    ball(0,h*.675,0,.048,h*.51,.045,p.includes('garlic')?'ivory':'herbroot',false);
    for(const x of [-.031,.032]){
      rod([[x*.41,.080,.006],[x,.044,.020],[x*1.29,.013,.044]],.012,'herbroot');
      if(high)beam([x,.081,.010],[x*1.51,.028,-.029],.008,'herbroot',.004,6);
    }
    for(let i=0;i<4;i++)beam([0,h*.98,0],[(i-1.5)*.027,h*1.51,(i%2-.5)*.042],.011,'leaf',.002,high?8:5);
    return;
  }
  if(p==='flax bundle'||p==='hops cones'){
    const h=.31;
    for(let i=0;i<(high?19:10);i++){
      const a=i*2.399,r=.131*Math.sqrt(i/19),x=Math.cos(a)*r,z=Math.sin(a)*r;
      beam([x,.011,z],[x*.81,h+random(i)*.021,z*.82],.009,p==='flax bundle'?'straw':'leaf',.005,high?8:5);
    }
    ring(k,.083,.015,0,.109,0,'rope');
    return;
  }
  const profile=p==='hay'?'grass':p==='flax'?'flower':p==='hops'?'vine':p==='nightshade'?'flower':'produce';
  return plants(k,{...item,profile,kind:p,skin:p==='hay'?'thatch':'leaf',floating:false,sparse:item.widthPx<23});
}

export function misc(k,item){
  const {box,beam,ball,move,rod,high,random}=k,p=item.profile,n=item.phase;
  move(face(item));
  if(p==='key ring')return jewelry(k,item);
  if(p.endsWith('wire')){
    const r=.117,w=.011,count=high?4:3;
    for(let j=0;j<count;j++)ring(k,r-j*.009,w,j*.009,.017+j*.015,-j*.008);
    return;
  }
  if(p==='cart'||p==='ore cart'){
    return smallProp(k,{...item,form:'cart',skin:'oak',phase:p==='cart'?n-0x187A:(n-0x1A82)%6});
  }
  if(p==='keg')return container(k,{...item,profile:'keg'});
  if(p==='book')return sceneProp(k,{...item,profile:'book'});
  if(p==='chains'){
    chain(k,1.067);return;
  }
  if(p==='flute'||p==='wand'){
    const L=p==='flute'?.361:.251;
    beam([-.074,.027,-L*.48],[.085,.063,L*.52],.018,p==='flute'?'brass':'timber',.014,high?12:7);
    for(let i=0;i<(high?7:4);i++){
      const t=i/(high?6:3);
      ball(mix(-.049,.066,t),mix(.046,.078,t),mix(-L*.32,L*.39,t),.009,.005,.009,i%3?'ink':'steel',true,true);
    }
    if(p==='wand')ball(.091,.082,L*.46,.043,.042,.036,'bluegem',true);
    return;
  }
  if(p==='bell'){
    lathe(k,[[0,.21],[.073,.208],[.094,.140],[.123,.065],[.158,.019],[.147,.003],[.125,.015],[.098,.059],[.081,.121],[0,.127]],0,0,0,'skin');
    ball(0,.016,0,.031,.031,.032,'steel',true);
    if(high)ring(k,.100,.007,0,.096,0,'brass');
    return;
  }
  if(p.includes('millstone')){
    const pair=p.endsWith('s'),L=.321,H=.235;
    for(const x of pair?[-.144,.241]:[0]){
      const mesh=new THREE.CylinderGeometry(L,L,H,high?22:12).toNonIndexed();
      mesh.rotateZ(Math.PI/2);k.put(mesh,'skin',[x,L,0]);
      ring(k,.068,.015,x+H*.524,L,0,'engraving','yz');
      if(high)for(let i=0;i<8;i++){
        const a=i*tau/8;
        beam([x+H*.527,L+Math.cos(a)*.11,Math.sin(a)*.11],[x+H*.528,L+Math.cos(a)*.251,Math.sin(a)*.252],.007,'rimstone',.006,6);
      }
    }
    return;
  }
  if(p==='basket'){
    bowlBasket(k);return;
  }
  if(p==='treasure chest'){
    const w=.732,d=.535,h=.297;
    box(w,h,d,0,h*.5,0,'treasurewood',.025);
    const cap=[[-d*.50,0],[d*.50,0],...Array.from({length:12},(_,i)=>[Math.cos(i*Math.PI/11)*d*.5,Math.sin(i*Math.PI/11)*.142])];
    move(face(item)+1,0,h,0);k.poly(cap,[],w,'treasurewood');move(face(item));
    for(const x of [-.298,.298]){
      rod([[x,.041,d*.51],[x,h,d*.52],[x,h+.110,d*.296],[x,h+.147,0],[x,h+.105,-d*.293],[x,h,-d*.522],
        [x,.035,-d*.518]],.036,'brass');
      if(high)for(const y of [.098,.199,.278])ball(x,y,d*.58,.020,.018,.013,'steel',true,true);
    }
    box(.092,.109,.037,0,.264,d*.568,'brass',.014);
    box(.019,.040,.013,0,.239,d*.650,'ink',.004);
    return;
  }
  if(p==='fur'){
    const layers=high?9:5;
    for(let i=0;i<layers;i++){
      const x=(i/(layers-1)-.5)*.513;
      box(.574/layers,.023,.459+(1-Math.abs(x)*3)*.076,x,.026,0,'fur',.012);
    }
    return;
  }
  if(p.endsWith('carcass')){
    const h=.899,w=p.startsWith('beef')?.228:.175;
    beam([-.167,h+.227,0],[.167,h+.227,0],.028,'timber',.022,high?9:5);
    ball(0,h*.476,0,w,h*.365,w*.58,'leather',false);
    for(const x of [-w*.63,w*.63]){
      beam([x,h*.642,0],[x*.57,h*.899,0],.048,'leather',.028,high?10:6);
      beam([x*.57,h*.899,0],[x*.61,h+ .229,0],.009,'rope',.007,high?8:5);
    }
    return;
  }
  throw Error(`Unmapped object ${p} ${n.toString(16)}`);
}

function bowlBasket(k){
  const r=.209,h=.186;
  lathe(k,[[0,0],[r*.76,0],[r*.84,h*.30],[r,h*.89],[r*.97,h],[r*.86,h],[r*.79,h*.71],[r*.62,.036],[0,.036]],0,0,0);
  for(let j=0;j<(k.high?8:5);j++)ring(k,r*(.82+.139*j/(k.high?7:4)),.009,0,(j+1)/(k.high?9:6)*h,0);
  k.rod([[-r*.949,h,0],[-r*.642,h+.108,0],[0,h+.151,0],[r*.638,h+.104,0],[r*.942,h,0]],.019,'rope');
}

export {display};
