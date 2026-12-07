import * as THREE from 'three';
import { props as previous } from '../orthographic-0652-0a5f/props.mjs';
import { lathe } from '../orthographic-0652-0a5f/furniture.mjs';
import { ring } from '../orthographic-0e54-126f/decor.mjs';

const tau=Math.PI*2;
const face=item=>item.axes[0]==='z'?1:0;
const clamp=THREE.MathUtils.clamp;

function ropeCoil(k,r,turns,thick,role='skin'){
  const pts=[];
  for(let i=0;i<=96;i++){
    const t=i/96,a=t*tau*turns,d=r*(.87-.65*t);
    pts.push([Math.cos(a)*d,.022+t*.049,Math.sin(a)*d]);
  }
  k.rod(pts,thick,role);
  if(k.high)k.rod([[r*.84,.048,0],[r,.028,.066],[r*1.23,.013,.076],[r*1.39,.019,.019]],thick*.69,role);
}

export function paperProps(k,item){
  const {box,beam,ball,move,rod,high,random}=k;
  const n=item.phase,p=item.profile,d=face(item);
  move(d);
  if(p==='books'){
    const count=[0x1305,0x130B,0x1311,0x1317,0x131D,0x1399].includes(n)?3:1;
    for(let i=0;i<count;i++){
      const angle=i%2*.211-.118;
      move(d+angle,(i%2-.5)*.13,i*.058,i*.027);
      const color=['bookred','bookamber','bookgreen','bookblue'][(n+i)%4];
      box(.244,.057,.294,0,.049,0,'ivory',.008);
      for(const y of [.023,.080])box(.270,.016,.316,0,y,0,color,.008);
      box(.036,.070,.316,-.119,.052,0,color,.012);
      if(high){
        for(const z of [-.084,.087])box(.203,.008,.011,.016,.091,z,'signgold',.002);
        for(const z of [-.1,.08])box(.007,.044,.011,-.138,.053,z,'signgold',.002);
      }
    }
    return;
  }
  if(p==='message in a bottle'){
    const g=new THREE.LatheGeometry([[0,0],[.077,0],[.090,.035],[.090,.273],[.064,.334],[.036,.359],
      [.032,.429],[.049,.437],[.047,.459],[0,.461]].map(([x,y])=>new THREE.Vector2(x,y)),high?23:12).toNonIndexed();
    g.rotateX(Math.PI*.483);k.put(g,'glass',[0,.071,-.224]);
    beam([0,.076,-.096],[0,.090,.126],.030,'paper',.029,high?14:8);
    beam([0,.089,.205],[0,.095,.252],.033,'cork',.029,high?12:7);
    return;
  }
  if(p==='tarot'||p==='deck of tarot'){
    const many=p==='tarot',count=many?3+n%4:1;
    for(let i=0;i<count;i++){
      move(d+i*.33,(i%3-1)*.144,0,(Math.floor(i/3)-.56)*.191);
      box(.102,many?.012:.048,.159,0,.018,0,'paper',.006);
      box(.078,.009,.132,0,many?.027:.044,0,['bookgreen','bookred','bookblue','bookamber'][(i+n)%4],.005);
      if(high)ball(.013,many?.032:.051,-.015,.019,.005,.022,'ivory',true,true);
    }
    return;
  }
  if(p==='rolled map'){
    beam([-.218,.051,0],[.213,.051,0],.045,'paper',.037,high?16:8);
    ring(k,.039,.010,0,.052,0,'red','yz');
    beam([-.122,.065,-.065],[.171,.045,-.073],.026,'paper',.018,high?10:6);
    return;
  }
  const w=.429,z=.339;
  box(w,.021,z,0,.014,0,'paper',.010);
  for(const x of [-w*.475,w*.472])beam([x,.031,-z*.484],[x,.031,z*.48],.015,'paper',.012,high?12:6);
  if(p==='deed'){
    for(let j=0;j<(high?8:5);j++)box(w*(.37+random(j+13)*.23),.003,.005,-.019,.028,-z*.33+j*.026,'ink',.001);
    ball(.107,.031,.101,.039,.010,.036,'red',true,true);
  }else{
    for(let i=0;i<4;i++){
      const x=(i-1.5)*.074,z0=(random(i)-.5)*.161;
      rod([[x-.051,.019,z0-.028],[x,.023,z0+.061],[x+.083,.021,z0-.039]],.008,i%2?'mapline':'ink');
    }
    if(high)for(const z0 of [-.102,.077])box(.344,.006,.008,0,.032,z0,'mapline',.002);
  }
}

export function display(k,item){
  const {box,beam,ball,poly,move,rod,high}=k,p=item.profile,n=item.phase,d=face(item);
  move(d);
  if(p==='bridle'){
    const outline=[[-.14,.01,.009],[-.173,.139,.004],[-.074,.294,.010],[.067,.275,.006],[.171,.111,.002],[.14,.037,0],[-.14,.01,.009]];
    rod(outline,.015,'skin');
    for(const x of [-.087,.073])ring(k,.038,.010,x,.042,.019,'brass','xy');
    return;
  }
  if(p==='mounted sword'){
    poly([[-.225,.017],[.216,.017],[.282,.297],[.198,.927],[-.192,.929],[-.277,.324]],[],.039,'timber');
    beam([0,.096,.049],[0,.721,.049],.032,'steel',.003,high?10:5);
    beam([0,.717,.052],[0,.871,.059],.032,'leather',.029,high?10:6);
    beam([-.109,.726,.053],[.107,.726,.053],.016,'brass',.013,high?11:6);
    return;
  }
  if(p==='decorative weapons'){
    const bow=n<=0x155F,paired=n>=0x1564,mixed=n>=0x1568;
    if(bow){
      rod([[-.098,.024,.012],[-.204,.218,.018],[-.225,.447,.021],[-.152,.722,.028],[.018,.916,.021]],.027,'timber');
      beam([-.098,.024,.011],[.018,.916,.022],.008,'linen',.006,high?7:5);
      for(const x of [-.133,.014,.123])beam([x,.14,.065],[x,.592,.065],.009,'steel',.004,high?9:5);
    }else{
      for(const x of (paired?[-.131,.132]:[0])){
        beam([x,-.022,0],[x*.72,.889,0],.029,'timber',.022,high?11:6);
        beam([x*.72,.803,.020],[x*.66,.963,.036],.026,'steel',.003,high?9:5);
        if(n<0x1564||mixed)ball(x*.73+.038,.858,.001,.072,.096,.022,'steel',true);
      }
      beam([-.226,.448,0],[.219,.531,0],.023,'trim',.022);
    }
    return;
  }
  if(p==='horse barding'){
    for(const x of [-.32,.32]){
      beam([x,.016,-.271],[x*.66,.627,-.029],.037,'timber',.025,high?10:6);
      beam([x,.017,.249],[x*.68,.582,.043],.038,'timber',.026,high?10:6);
    }
    ball(0,.593,-.009,.329,.224,.224,'skin',false);
    ball(.180,.766,-.029,.145,.178,.125,'skin',true);
    if(high)for(let j=0;j<6;j++)rod([[-.29+j*.085,.644,.198],[-.27+j*.084,.756,.112],[-.263+j*.082,.783,.006]],.013,'steel');
    return;
  }
  // Mannequin stand; its armor is a display rather than a mobile.
  box(.399,.097,.377,0,.047,0,'rimstone',.016);
  beam([0,.072,0],[0,1.408,0],.037,'timber',.031,high?10:6);
  for(const x of [-.092,.093]){
    beam([x,.15,.004],[x*.77,.676,-.008],.047,'steel',.051,high?10:6);
    ball(x,.164,.062,.063,.048,.094,'skin',true);
    ball(x,.533,.044,.067,.071,.061,'brass',true,true);
  }
  ball(0,.878,0,.166,.245,.112,'skin',false);
  ball(0,1.158,.009,.091,.113,.079,'steel',true);
  if(n%2===0)ball(0,1.254,.014,.062,.035,.071,'red',true,true);
  for(const s of [-1,1]){
    ball(s*.167,1.01,.009,.076,.095,.072,'steel',true);
    beam([s*.149,1.01,0],[s*.224,.754,.068],.039,'skin',.029,high?11:6);
  }
}

function roundBowl(k,r,h,role='skin'){
  lathe(k,[[0,0],[r*.53,0],[r*.69,h*.13],[r*.87,h*.51],[r,h*.93],[r*.98,h],
    [r*.90,h],[r*.80,h*.69],[r*.57,h*.26],[0,h*.26]],0,0,0,role);
}

export function food(k,item){
  const {box,ball,beam,move,high,random}=k,p=item.profile,n=item.phase;
  move(face(item));
  if(p==='grapes'){
    const count=high?21:13;
    for(let i=0;i<count;i++){
      const a=i*2.399,r=.128*Math.sqrt(i/count);
      ball(Math.sin(a)*r,.041+random(i+8)*.121,Math.cos(a)*r,.040,.040,.042,'grape',false,true);
    }
    beam([.029,.172,.039],[.104,.242,.043],.010,'leaf',.005,high?9:5);
    return;
  }
  if(p.includes('leg')||p==='loaf of bread'){
    if(p==='loaf of bread'){
      ball(0,.104,0,.209,.104,.137,'bread',false);
      if(high)for(const x of [-.093,0,.094])beam([x,.194,-.033],[x+.017,.191,.056],.011,'crust',.006,7);
    }else{
      const raw=p.startsWith('raw'),l=p.includes('lamb')?.206:.147;
      ball(-.034,.073,0,l*.787,l*.502,l*.69,raw?'rawmeat':'cooked',false);
      beam([.046,.046,.013],[l*.939,.054,.032],.024,'ivory',.022,high?12:7);
      ball(l,.054,.035,.046,.028,.031,'ivory',true);
    }
    return;
  }
  if(item.food==='cookie'){
    const tray=p.startsWith('pan'),w=.536;
    if(tray){
      box(w,.038,w*.85,0,.022,0,'pewter',.014);
      for(const x of [-w*.48,w*.48])box(.042,.045,w*.88,x,.042,0,'pewter',.010);
    }else roundBowl(k,.259,.051,'pewter');
    for(let i=0;i<8;i++){
      const a=i*2.399,r=.202*Math.sqrt(i/8),x=Math.cos(a)*r,z=Math.sin(a)*r*.76;
      ball(x,.064,z,.058,.025,.055,'bread',false);
      if(high)for(const dx of [-.019,.017])ball(x+dx,.088,z+.012,.012,.006,.010,'crust',true,true);
    }
    return;
  }
  const large=p.includes('large')||item.food==='soup',r=large?.213:.147,h=large?.132:.111;
  roundBowl(k,r,h);
  if(item.food==='plain')return;
  if(item.food==='soup'){
    lathe(k,[[0,h*.67],[r*.86,h*.67],[r*.84,h*.73],[0,h*.73]],0,0,0,'broth');
    if(high)for(let j=0;j<6;j++){
      const a=j*2.399;ball(Math.cos(a)*r*.39,h*.74,Math.sin(a)*r*.39,.026,.010,.030,'carrot',true,true);
    }
  }else{
    const count=high?18:11;
    for(let i=0;i<count;i++){
      const a=i*2.399,d=Math.sqrt(i/count)*r*.70;
      ball(Math.sin(a)*d,h*.65+random(i+7)*.042,Math.cos(a)*d,.021+.013*random(i),.026,.026,
        {carrot:'carrot',corn:'grain',greens:'leaf',potato:'potato'}[item.food],true,true);
    }
  }
}

export function props(k,item){
  const {box,beam,poly,ball,rod,move,random,high,put}=k,p=item.profile;
  const d=face(item);
  move(d);
  if(p==='anchor')return previous(k,{...item,form:'anchor'});
  if(p==='rope'||p==='roll of string'){
    ropeCoil(k,p==='rope'?.232:.122,p==='rope'?3.4:2.5,p==='rope'?.021:.013);
    return;
  }
  if(p==='ornate box'){
    box(.587,.281,.417,0,.141,0,'timber',.023);
    const h=.289,r=.207,cap=[[-r,0],[r,0],...Array.from({length:12},(_,i)=>[Math.cos(i*Math.PI/11)*r,Math.sin(i*Math.PI/11)*.134])];
    move(d+1,0,h,0);poly(cap,[],.586,'timber');move(d);
    for(const x of [-.219,.218]){
      rod([[x,.064,.207],[x,.269,.208],[x,.391,.128],[x,.428,0],[x,.387,-.132],[x,.262,-.216]],.025,'brass');
      if(high)for(const y of [.089,.213,.278])ball(x,y,.224,.019,.021,.012,'rimwood',true,true);
    }
    box(.077,.086,.033,0,.264,.224,'brass',.007);return;
  }
  if(p==='lockpick'||p==='lockpicks'){
    const count=p==='lockpick'?1:3;
    for(let i=0;i<count;i++){
      const x=i*.061;
      beam([x-.066,.020,-.155],[x+.021,.028,.159],.010,'skin',.006,high?10:6);
      ball(x-.064,.022,-.159,.019,.014,.024,'timber',true,true);
    }
    return;
  }
  if(p==='brush'){
    const l=.227;
    beam([-.142,.025,-.006],[.099,.037,-.006],.017,'timber',.012,high?10:6);
    box(.069,.046,.071,.098,.037,-.007,'brass',.008);
    for(let i=0;i<(high?9:5);i++){
      const d=i/(high?8:4)-.50;
      beam([.116,.031,d*.056],[.180,.019,d*.063],.008,'bristle',.006,6);
    }
    return;
  }
  if(p==='seive'){
    lathe(k,[[0,0],[.120,0],[.149,.028],[.160,.071],[.147,.085],[.135,.068],[.127,.036],[0,.035]],0,0,0,'timber');
    const n=high?9:6;
    for(let x=0;x<n;x++){
      const f=(x/(n-1)-.50)*.234,w=Math.sqrt(Math.max(.011,.13**2-f**2));
      for(let a=0;a<2;a++){move(d+a);beam([-w,.043,f],[w,.043,f],.004,'wrought',.004,6);}
    }
    return;
  }
  if(p==='plough'||p==='harrow'){
    const rail=p==='plough'?.176:.356;
    for(const x of [-rail,rail]){
      beam([x,.066,-.385],[x*.82,.208,.335],.037,'timber',.031,high?11:7);
      if(p==='plough'){
        rod([[x,.141,-.271],[x,.247,-.105],[x*.83,.478,.183]],.029,'timber');
        ring(k,.152,.025,x,.152,.162,'rimwood','yz');
      }
    }
    for(let j=0;j<(p==='harrow'?4:2);j++){
      const z=(j-1.5)*.176;
      beam([-rail,.119,z],[rail,.116,z],.039,'timber',.035);
      if(high)for(const x of [-rail*.69,rail*.67])ball(x,.119,z,.023,.027,.021,'steel',true,true);
    }
    box(.201,.061,.212,0,.095,-.284,'steel',.013);
    return;
  }
  if(p==='ship model'){
    const hull=new THREE.SphereGeometry(1,high?23:12,high?14:8).toNonIndexed();
    hull.scale(.182,.113,.433);k.put(hull,'timber',[0,.093,0]);
    for(const z of [-.197,.132]){
      beam([0,.103,z],[0,.742,z],.020,'timber',.015,high?11:7);
      poly([[-.191,.331],[.188,.331],[.161,.654],[-.162,.654]],[],.018,'linen');
      beam([-.193,.671,z],[.196,.671,z],.016,'trim',.014,high?9:5);
    }
    return;
  }
  if(p==='dipping stick'){
    for(let j=0;j<5;j++){
      const x=(j-2)*.059;
      beam([x,.026,-.125],[x*.73,.26,.091],.010,'timber',.009,high?8:5);
      ball(x*.78,.244,.089,.015,.036,.016,'wax',false,true);
    }
    return;
  }
  if(p==='beeswax'){
    const count=[0x1422,0x1423].includes(item.phase)?1:3;
    for(let j=0;j<count;j++){
      const x=(j-1)*.085,z=(j%2)*.057;
      lathe(k,[[.043,0],[.046,0],[.049,.017],[.040,.024],[.020,.030],[.015,.028],[.018,.002],[.043,0]],x,.005,z,'wax');
      if(high)ball(x+.033,.028,z,.017,.011,.015,'grain',true,true);
    }
    return;
  }
  if(p==='pot of wax'){
    roundBowl(k,.165,.147,'pewter');
    lathe(k,[[0,0],[.137,0],[.134,.018],[0,.018]],0,.091,0,'wax');
    for(const x of [-.145,.146])rod([[x,.035,0],[x*1.30,.064,0],[x*1.30,.120,0],[x,.123,.015]],.014,'wrought');
    return;
  }
  if(p==='candle'){
    const h=item.spriteHeightPx<14?.103:.224;
    lathe(k,[[0,0],[.050,0],[.048,.061],[.038,h*.92],[.034,h],[0,h]],0,0,0,'wax');
    beam([0,h-.003,0],[0,h+.028,0],.005,'wrought',.004,high?8:6);
    if([0x142D,0x142E,0x1430,0x1431,0x1432,0x1434,0x1435,0x1436].includes(item.phase)){
      ball(.010,h+.051,0,.023,.059,.022,'flame',true);
    }
    if(high)for(const x of [-.023,.027])ball(x,h*.44,.027,.013,.041,.014,'wax',true,true);
    return;
  }
  if(p==='glowing crystal'){
    for(let i=0;i<6;i++){
      const a=i*2.399,r=i===0?0:.124+random(i)*.048,x=Math.sin(a)*r,z=Math.cos(a)*r,h=i===0?.593:.177+random(i+11)*.248;
      const points=[[0,0],[i===0?.127:.082,0],[i===0?.145:.091,h*.574],[i===0?.125:.067,h*.86],[.022,h],[0,h]];
      lathe(k,points,x,0,z,'crystalglow');
    }
    return;
  }
  if(p==='gold belt'){
    const pts=Array.from({length:20},(_,i)=>[(i/19-.5)*.47,.023+Math.sin(i*.51)*.017,Math.sin(i*.38)*.046]);
    rod(pts,.017,'brass');
    for(const x of [-.236,.236])ball(x,.035,0,.025,.022,.029,'signgold',true);
    return;
  }
  if(p==='loose grain'){
    for(let i=0;i<(high?29:16);i++){
      const a=i*2.399,r=Math.sqrt(i/29)*.184;
      ball(Math.cos(a)*r,.016,Math.sin(a)*r,.017,.012,.029,'skin',true,true);
    }
    return;
  }
  throw Error(`Missing accessory ${p}`);
}
