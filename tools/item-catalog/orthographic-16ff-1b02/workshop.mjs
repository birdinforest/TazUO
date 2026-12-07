import * as THREE from 'three';
import { lathe } from '../orthographic-0652-0a5f/furniture.mjs';
import { ring } from '../orthographic-0e54-126f/decor.mjs';
import { furniture as room } from '../orthographic-0a60-0e53/interior.mjs';

const tau=Math.PI*2;
const face=item=>item.axes[0]==='z'?1:0;
const mix=THREE.MathUtils.lerp;

function bowl(k,r,h,x=0,y=0,z=0,role='skin'){
  lathe(k,[[0,0],[r*.58,0],[r*.73,h*.17],[r*.95,h*.73],[r,h*.92],[r*.98,h],[r*.88,h],
           [r*.79,h*.67],[r*.57,h*.29],[0,h*.25]],x,y,z,role);
}

function vial(k,x,y,z,r,h,liquid,style='upright'){
  const {put,beam,ball,high}=k;
  if(style==='retort'){
    ball(x,y+r,z,r,r*.84,r,'glass',false);
    k.rod([[x+r*.46,y+r*.91,z],[x+r*.90,y+r*1.48,z],[x+r*1.51,y+r*1.20,z],[x+r*1.72,y+r*.93,z]],r*.32,'glass');
    if(liquid)ball(x,y+r*.74,z,r*.81,r*.52,r*.84,liquid,false);
    return;
  }
  const H=style==='short'?h*.58:h;
  const pts=style==='beaded'?[[0,0],[r*.48,.009],[r*.92,H*.13],[r*.78,H*.24],[r*.42,H*.32],[r*.37,H*.47],
      [r*.82,H*.68],[r*.65,H*.81],[r*.37,H*.88],[r*.44,H*.95],[r*.50,H],[r*.32,H],[0,H*.88]]:
    [[0,0],[r*.62,.008],[r*.89,H*.12],[r,H*.22],[r*.837,H*.40],[r*.51,H*.52],[r*.36,H*.65],
      [r*.33,H*.91],[r*.51,H*.96],[r*.49,H],[r*.37,H],[r*.27,H*.91],[r*.26,H*.59],[0,H*.42]];
  lathe(k,pts,x,y,z,'glass');
  if(liquid){
    const level=style==='short'?.43:style==='beaded'?.62:.29;
    lathe(k,[[0,0],[r*.61,.013],[r*.81,H*.149],[r*.779,H*level],[0,H*level]],x,y,z,liquid);
  }
  if(high&&style==='beaded')ring(k,r*.52,.010,x,y+H*.421,z,'glass');
}

export function laboratory(k,item){
  const {box,beam,ball,move,rod,high,random}=k,p=item.profile,n=item.phase;
  move(item.style==='retort'?(n<0x1835?2:0):face(item));
  if(p==='flask'||p==='potion'||p==='empty vials'||p==='full vials'){
    const count=p.includes('vials')?5:1;
    const r=p.includes('vials')?.043:p==='potion'?.064:.081;
    for(let i=0;i<count;i++){
      const x=(i%3-1)*(count>1?.114:0),z=(Math.floor(i/3)-(count>1?.38:0))*.098;
      const liquid=p==='empty vials'||[0x182D,0x1832,0x1835,0x183A,0x183D].includes(n)?null:'liquid';
      vial(k,x,0,z,r,p.includes('vials')?.161:p==='potion'?.214:.352,liquid,item.style);
      if(p==='potion')box(.053,.038,.052,0,.207,0,'cork',.004);
    }
    if(count>1)box(.339,.046,.240,0,-.019,0,'timber',.012);
    return;
  }
  if(p==='hourglass'){
    const sideways=n===0x1812, H=.249,R=.088;
    if(sideways){
      const coords=[[0,0],[R*.81,0],[R*.68,.041],[R*.20,.103],[R*.16,.124],[R*.22,.145],[R*.71,.212],[R*.83,H],[0,H]];
      const g=new THREE.LatheGeometry(coords.map(p=>new THREE.Vector2(...p)),high?23:12).toNonIndexed();
      g.rotateZ(-Math.PI/2);k.put(g,'glass',[-H*.5,R*.91,0]);
      for(const x of [-H*.514,H*.505])beam([x-.011,R*.91,0],[x+.014,R*.91,0],R,'timber',R,high?15:9);
    }else{
      lathe(k,[[0,0],[R*.77,0],[R*.70,.040],[R*.32,.082],[R*.17,.119],[R*.20,.131],[R*.41,.162],[R*.69,.205],[R*.77,H],[0,H]],0,.023,0,'glass');
      for(const h of [.025,H+.023])lathe(k,[[0,0],[R,0],[R*.99,.035],[0,.035]],0,h-.017,0,'timber');
      const phase=(n-0x1810)%5;
      lathe(k,[[0,0],[R*.67,0],[R*.499,.030],[R*.091,.024+phase*.009],[0,.030+phase*.009]],0,.044,0,'sand');
      if(phase<4)lathe(k,[[0,0],[R*.44,0],[R*.58,.02],[0,.022]],0,.219-phase*.009,0,'sand');
      if(high)beam([0,.129,0],[0,.075+.006*phase,0],.004,'sand',.003,6);
    }
    return;
  }
  if(p==='heating stand'||p==='flask stand'){
    const h=p==='flask stand'?.191:.524;
    if(p==='flask stand'){
      for(let i=0;i<3;i++){
        const a=i*tau/3;beam([Math.cos(a)*.145,0,Math.sin(a)*.145],[Math.cos(a)*.118,h,Math.sin(a)*.118],.016,'steel',.013,high?9:5);
      }
      ring(k,.122,.015,0,h,0,'steel'); return;
    }
    beam([-.116,0,-.069],[-.116,h,-.069],.021,'steel',.019,high?11:6);
    beam([-.117,h,-.069],[.168,h,-.061],.023,'steel',.018,high?11:6);
    ring(k,.085,.013,.115,.286,-.022,'steel');
    bowl(k,.069,.058,.118,.034,-.024,'brass');
    if(n%4!==3)ball(.119,.109,-.019,.026,.047,.025,'flame',true);
    return;
  }
  if(p==='scales'){
    const w=.336,h=.51;
    lathe(k,[[0,0],[.131,0],[.129,.031],[.072,.068],[.035,.113],[.020,h*.84],[0,h]],0,0,0,'brass');
    beam([-w,h*.87,0],[w,h*.87,0],.015,'brass',.013,high?9:5);
    for(const x of [-w,w]){
      bowl(k,.104,.046,x,.182,0,'brass');
      for(let j=0;j<3;j++){
        const a=j*tau/3;
        beam([x+Math.cos(a)*.091,.216,Math.sin(a)*.091],[x,h*.87,0],.005,'steel',.005,6);
      }
    }
    return;
  }
  if(p==='skull with candle'){
    ball(0,.095,0,.101,.097,.094,'bone',false);
    ball(0,.045,.061,.074,.043,.046,'bone',true);
    for(const x of [-.044,.044])ball(x,.103,.079,.033,.026,.023,'ink',true,true);
    const H=.192+(n%4)*.020;
    lathe(k,[[0,0],[.034,0],[.031,H*.73],[.028,H],[0,H]],0,.164,0,'wax');
    if(n%4!==2)ball(.009,H+.201,0,.020,.045,.023,'flame',true);
    if(high)for(let i=0;i<6;i++)box(.011,.022,.016,(i-2.5)*.018,.046,.105,'bone',.003);
    return;
  }
  if(p==='cauldron'){
    bowl(k,.292,.285,0,.077,0,'skin');
    for(const x of [-.286,.286]){
      ring(k,.058,.016,x,.245,0,'wrought','xy');
      beam([x*.66,.013,.130],[x*.728,.123,.116],.035,'wrought',.028,high?9:5);
    }
    for(let i=0;i<(high?20:12);i++){
      const a=i*2.399,r=.230*Math.sqrt(i/20);
      ball(Math.cos(a)*r,.301+random(i)*.038,Math.sin(a)*r,.039,.024,.036,i%3===0?'charcoal':'embertex',true);
    }
    return;
  }
  if(p==='clay urn'){
    const tall=n<=0x1AFD,r=tall?.176:.220,h=tall?.578:.38;
    lathe(k,[[0,0],[r*.48,0],[r*.64,h*.12],[r*.85,h*.29],[r,h*.59],[r*.83,h*.78],[r*.52,h*.85],
       [r*.48,h*.94],[r*.61,h*.96],[r*.57,h],[r*.48,h],[r*.36,h*.83],[0,h*.19]],0,0,0);
    for(const x of [-r*.80,r*.80])rod([[x,h*.84,0],[x*1.28,h*.79,0],[x*1.37,h*.69,0],[x*.96,h*.54,0]],.022,'skin');
    return;
  }
  // Display clusters of cups, with open interiors and independent handles.
  const count=p==='glass mugs'?11:12;
  box(.533,.053,.473,0,.022,0,'timber',.01);
  for(let j=0;j<count;j++){
    const x=(j%4-1.5)*.112,z=(Math.floor(j/4)-.97)*.132;
    const role=p==='glass mugs'?'glass':'silver';
    if(p==='goblets'){
      lathe(k,[[0,0],[.041,0],[.043,.013],[.016,.021],[.010,.049],[.048,.103],[.046,.123],[.037,.123],[.026,.072],[0,.058]],x,.052,z,role);
    }else{
      bowl(k,.053,.103,x,.048,z,role);
      rod([[x+.044,.069,z],[x+.077,.082,z],[x+.078,.124,z],[x+.046,.135,z]],.010,role);
    }
  }
}

function supports(k,w,d,h,role='timber'){
  const {box,beam,high}=k;
  for(const x of [-w*.416,w*.416])for(const z of [-d*.417,d*.417]){
    beam([x*1.077,.014,z*1.07],[x,h-.035,z],.044,role,.039,high?11:6);
  }
}

function planks(k,w,d,y,role='timber',n=6){
  for(let j=0;j<n;j++)k.box(w,.070,d/n-.008,0,y,(j+.5)*d/n-d/2,role,.011);
}

function flourMill(k,item){
  const {box,ball,beam,rod,move,high,random}=k;
  const n=item.phase,orientation=face(item);
  move(orientation);
  if(item.style==='end'){
    const h=1.60;
    box(.133,h,.139,0,h*.50,0,'timber',.016);
    for(const y of [.192,.534,.874,1.216]){
      beam([-.096,y,.044],[.113,y+.139,.201],.035,'rimwood',.027,high?10:6);
      if(high)ball(.076,y+.116,.176,.020,.016,.018,'iron',true,true);
    }
    box(.251,.147,.221,0,h-.094,.021,'timber',.018);
    return;
  }
  const w=.645,d=.477,h=.827;
  supports(k,w,d,h);
  box(w,.132,d,0,h-.076,0,'timber',.021);
  box(w*.873,h*.76,d*.853,0,h*.39,0,'timber',.017);
  for(const x of [-.265,.264]){
    box(.047,.544,.053,x,.419,.241,'rimwood');
    if(high)for(const y of [.202,.367,.612])ball(x,y,.276,.023,.020,.016,'iron',true,true);
  }
  lathe(k,[[0,.005],[.186,.005],[.195,.049],[.169,.084],[.162,.116],[.203,.166],[.189,.193],[0,.199]],0,h-.021,0,'marble');
  ring(k,.172,.023,0,h+.164,0,'wrought');
  lathe(k,[[0,0],[.103,0],[.116,.055],[.081,.156],[.103,.237],[0,.241]],0,h+.166,0,'timber');
  if(n%3!==0){
    for(const x of [-.301,.301])ring(k,.107,.017,x,.478,.266,'brass','xy');
    beam([-.319,.477,.276],[.306,.481,.265],.023,'wrought',.023,high?11:6);
  }
  if(high)for(let i=0;i<5;i++)box(w*.64,.012,.010,0,.204+i*.119,.246,'joints',.002);
}

export function fixture(k,item){
  const {box,beam,ball,rod,move,poly,high,random}=k;
  const p=item.profile,n=item.phase,orientation=face(item);
  move(orientation);
  if(p==='flour mill')return flourMill(k,item);
  if(p==='crank'){
    rod([[-.164,.018,-.093],[-.059,.032,-.025],[.025,.061,.026],[.131,.045,.141],[.220,.122,.170]],.012,'steel');
    ball(.224,.123,.173,.019,.027,.021,'timber',true);
    return;
  }
  if(p==='unlabelled'){
    box(.172,.433,.083,0,.216,0,'skin',.012);
    beam([0,.031,0],[.143,.382,.033],.024,'timber',.014,high?9:5);
    if(high)ball(.023,.269,.052,.029,.022,.018,'steel',true,true);
    return;
  }
  if(p==='dishing stump'){
    lathe(k,[[0,0],[.193,0],[.248,.030],[.202,.138],[.214,.492],[.199,.507],[.153,.511],
       [.145,.477],[.091,.410],[0,.405]],0,0,0,'timber');
    ring(k,.172,.016,0,.494,0,'rimwood');
    if(high)for(let j=0;j<9;j++){
      const a=j*tau/9;
      beam([Math.cos(a)*.18,.061,Math.sin(a)*.182],[Math.cos(a)*.213,.441,Math.sin(a)*.201],.007,'joints',.004,6);
    }
    return;
  }
  if(p==='towel'||p==='pillow'){
    const w=p==='pillow'?.296:.445,d=p==='pillow'?.279:.439;
    box(w,.064,d,0,.033,0,'linen',.027);
    if(high)for(const z of [-d*.33,d*.35])beam([-w*.474,.069,z],[w*.466,.069,z],.006,'thread',.004,6);
    return;
  }
  if(p==='ruined bed'){
    return room(k,{...item,phase:0xA70+((n-0x1894)%4),profile:'bed',damaged:true,quarter:true,cloth:'linen',drape:true});
  }
  if(p==='golden throne'){
    const w=.731,h=1.274,d=.646;
    supports(k,w,d,.505,'brass');
    planks(k,w,d,.502,'brass',4);
    box(w*.74,.094,d*.84,0,.571,0,'velvet',.030);
    poly([[-w*.484,.521],[-w*.496,1.103],[-w*.405,1.262],[0,1.380],[w*.393,1.260],[w*.500,1.115],[w*.486,.522]],[],.173,'brass');
    box(w*.704,.547,.049,0,.931,.081,'velvet',.023);
    for(const x of [-w*.49,w*.49]){
      box(.101,.086,d*.773,x,.772,.068,'brass',.013);
      rod([[x,.506,.026],[x*1.04,.616,.086],[x,.723,.213],[x*.97,.758,.324]],.048,'brass');
      ball(x,.763,.332,.087,.077,.076,'brass',false);
    }
    if(high)for(const x of [-.21,0,.209])ball(x,h+.060,.087,.049,.036,.019,'trim',true,true);
    return;
  }
  if(p==='old book shelf')return room(k,{...item,profile:'dusty bookcase',damaged:true});
  if(p==='partition'||p==='bar door'||p==='wooden wall'){
    const h=p==='bar door'?.994:p==='wooden wall'?2.33:1.51,w=p==='wooden wall'?1.16:.78;
    for(let i=0;i<6;i++){
      const x=(i-2.5)*w/6;
      box(w/6-.009,h,.082,x,h*.5,0,'timber',.011);
    }
    for(const y of [h*.095,h*.46,h*.90])box(w+.012,.067,.123,0,y,.022,'rimwood',.008);
    for(const x of [-w*.458,w*.458])box(.063,h,.149,x,h*.50,.018,'rimwood',.009);
    if(high)for(const x of [-w*.37,w*.369])box(.028,.075,.016,x,h*.489,.093,'iron',.005);
    return;
  }
  if(p==='vise'){
    box(.368,.051,.139,0,.028,0,'timber',.015);
    for(const x of [-.113,.114])box(.065,.118,.167,x,.117,0,'steel',.012);
    beam([-.187,.087,.079],[.171,.086,.079],.023,'wrought',.020,high?9:6);
    if(high)ring(k,.068,.013,.184,.093,.083,'iron','yz');
    return;
  }
  if(p==='display case'){
    const pedestal=.917;
    const decorative=[[0,0],[.177,0],[.197,.039],[.149,.081],[.093,.126],[.079,.223],[.110,.352],
      [.039,.502],[.031,.760],[.152,.886],[.140,.927],[0,.933]];
    lathe(k,decorative,0,0,0,'brass');
    const g=new THREE.CapsuleGeometry(.140,.308,high?9:5,high?15:9).toNonIndexed();
    k.put(g,'glass',[0,pedestal+.235,0]);
    ball(0,pedestal+.226,0,.079,.124,.077,'redgem',true);
    for(const x of [-.109,.106])beam([x,.451,.024],[x*.51,.759,-.014],.018,'leaf',.018,high?9:5);
    return;
  }
  const curved=p==='bar'&&n<=0x1913, top=p==='massage table'?'linen':'rimwood';
  const w=p.includes('bench')?.982:.782,d=p==='massage table'?1.312:p==='bar'?.745:.715,h=p==='massage table'?.565:.742;
  supports(k,w,d,h);
  if(curved){
    const angle=n%2===0?1:-1,outline=[];
    const deck=(x,z)=>[x,h+.025,z,x/w+.5,z/d+.5];
    const segments=high?18:10;
    for(let i=0;i<=segments;i++){
      const a=i/segments*Math.PI;
      outline.push(deck(Math.cos(a)*w*.51,angle*Math.sin(a)*d*.49));
    }
    outline.push(deck(-w*.51,-angle*d*.48),deck(w*.51,-angle*d*.48));
    for(let i=0;i<outline.length;i++){
      const a=outline[i],b=outline[(i+1)%outline.length];
      beam(a.slice(0,3),b.slice(0,3),.033,'rimwood',.027,high?9:5);
    }
    for(let j=0;j<6;j++){
      const x=(j-2.5)*w*.162,depth=d*(.465+.475*Math.sqrt(1-(2*x/w)**2));
      box(w*.163,.087,depth,x,h,angle*(depth-d*.94)/2,top,.014);
    }
  }else planks(k,w,d,h,top,6);
  for(const z of [-d*.445,d*.445])box(w*.916,.092,.067,0,h-.098,z,'timber',.012);
  if(p==='bar'){
    box(w*.88,h*.79,.062,0,h*.409,d*.445,'timber',.018);
    for(const x of [-w*.35,w*.35])for(const y of [.164,.509])box(w*.242,.184,.024,x,y,d*.492,'rimwood',.011);
    if(high)for(const x of [-w*.411,w*.408])box(.058,h*.722,.071,x,h*.406,d*.47,'rimwood',.009);
  }else if(p.includes('bench')){
    for(const z of [-d*.268,d*.27])box(w*.74,.048,.106,0,.346,z,'timber',.008);
    if(p.startsWith('woodworker')&&n%2===1){
      box(.114,.104,.194,w*.441,h+.04,d*.279,'wrought',.012);
      beam([w*.477,h+.131,d*.28],[w*.564,h+.113,d*.33],.015,'steel',.011,high?9:5);
    }
  }
}

function coal(k,{w,d,y,count,glowing}){
  for(let i=0;i<count;i++){
    const a=i*2.399,r=Math.sqrt(i/count),x=Math.cos(a)*w*.465*r,z=Math.sin(a)*d*.435*r;
    k.ball(x,y+k.random(i+21)*.045,z,.049,.028+.014*k.random(i+5),.051,
           glowing&&i%3!==0?(i%3===1?'flametex':'embertex'):'charcoal',true,true);
  }
}

export function firework(k,item){
  const {box,beam,ball,move,rod,random,high}=k,p=item.profile,n=item.phase;
  move(face(item));
  if(p==='bellows'){
    const spread=.16+(n%4)*.034,depth=.563;
    box(.556,.043,depth,0,.036,0,'timber',.047);
    for(let j=0;j<5;j++)box(.495-j*.018,.051,depth*.89-j*.029,0,.073+j*spread*.143,0,'leather',.022);
    box(.531,.044,depth*.95,0,.088+spread*.71,0,'timber',.043);
    for(const x of [-.048,.051])beam([x,spread*.68,-.22],[x*1.98,spread*.82,-.48],.026,'timber',.020,high?9:6);
    if(high)for(const x of [-.219,.217])ball(x,.096+spread*.70,.126,.028,.022,.027,'brass',true,true);
    return;
  }
  if(p==='forge'){
    const ret=item.style==='return',w=ret?.75:.95,d=ret?.77:.632,h=.496;
    for(let j=0;j<3;j++){
      // Mortared, rounded courses under a continuous open top.
      const y=(j+.5)*h/3;
      for(const x of [-w*.489,w*.489])for(let i=0;i<4;i++){
        const z=(i-1.5)*d*.249;
        box(.143,h/3-.011,d*.24,x+(j%2-.5)*.018,y,z,'skin',.022);
      }
      for(const z of [-d*.526,d*.525])for(let i=0;i<4;i++){
        const x=(i-1.5)*w*.263;
        box(w*.242,h/3-.008,.127,x,y,z,'skin',.021);
      }
    }
    box(w,.064,d,0,h*.701,0,'charcoal',.011);
    coal(k,{w,d,y:h*.787,count:high?35:21,glowing:true});
    return;
  }
  if(p==='brazier'){
    const standing=n===0x19AA,tall=n===0x194D||n===0x194E,h=standing?.97:tall?.809:.137;
    if(standing||tall){
      lathe(k,[[0,0],[.169,0],[.127,.047],[.040,.083],[.025,h-.049],[.057,h-.019],[0,h]],0,0,0,'wrought');
      if(tall)for(const x of [-.143,.144]){
        rod([[x,.073,0],[x*1.22,h*.39,.049],[x,h*.764,.015],[x*.67,h+.164,.033]],.021,'wrought');
      }
    }
    bowl(k,.194,.102,0,h,0,'iron');
    coal(k,{w:.328,d:.328,y:h+.076,count:high?18:11,glowing:true});
    return;
  }
  if(p==='fire'){
    const count=high?13:8;
    const base=.151+.018*(n%4);
    for(let i=0;i<count;i++){
      const a=i*2.399,r=base*.73*Math.sqrt(i/count),x=Math.cos(a)*r,z=Math.sin(a)*r,h=.092+(n%6)*.019+random(i+23)*.082;
      beam([x,.015,z],[x*.59+.052,h,z*.671],.029+.014*random(i),i%4===0?'embertex':'flametex',.002,high?9:6);
    }
    return;
  }
  coal(k,{w:.48,d:.42,y:.014,count:high?19:12,glowing:false});
}
