import * as THREE from 'three';
import { cylinder } from './architecture.mjs';

const facing=item=>item.axes[0]==='z'?1:0;
const clamp=(v,l,r)=>THREE.MathUtils.clamp(v,l,r);

export function lathe(k,coords,x,y,z,role='skin'){
  const points=coords.map(([r,h])=>new THREE.Vector2(r,h));
  const mesh=new THREE.LatheGeometry(points,k.high?28:14).toNonIndexed();
  k.put(mesh,role,[x,y,z]);
}

function drawer(k,w,h,d,x,y,z,handle='bronze'){
  const {box,beam,rod,high}=k;
  box(w,h,d,x,y,z,'skin',.014);
  box(w-.08,h*.64,.023,x,y,z+d/2+.009,'skin',.014);
  box(w-.03,.024,.061,x,y+h*.43,z+d/2+.025,'trim',.005);
  for(const off of [-1,1]){
    box(.038,.058,.016,x+off*w*.098,y,z+d/2+.020,handle,.005);
  }
  rod([[x-w*.10,y+.008,z+d/2+.032],[x,y-.027,z+d/2+.062],[x+w*.10,y+.008,z+d/2+.032]],high?.011:.014,handle);
  if(high)for(const off of [-1,1])beam([x+off*w*.089,y-.017,z+d/2+.021],[x+off*w*.089,y+.018,z+d/2+.021],.011,'steel');
}

export function furniture(k,item){
  const {box,move,beam,high,ball,rod}=k;
  const n=item.phase,profile=item.profile,position=facing(item);
  move(position);
  if(profile==='stool'){
    const top=.57;
    cylinder(k,.244,.085,.244,0,top,0);
    for(let i=0;i<3;i++){
      const a=i*2*Math.PI/3;
      beam([Math.sin(a)*.214,0,Math.cos(a)*.214],[Math.sin(a)*.152,top-.04,Math.cos(a)*.152],.031,'skin',.036,high?11:6);
      beam([Math.sin(a)*.173,.25,Math.cos(a)*.173],[0,.239,0],.017,'skin',.019);
    }
    return;
  }
  if(profile==='drawer'){
    const mini=n>=0xA3E;
    const w=mini?.32:.57,d=mini?.31:.52,h=.128;
    for(const x of [-w/2,w/2])box(.036,h,d,x,h/2,0,'skin',.004);
    box(w,h,.034,0,h/2,-d/2,'skin',.004);
    box(w,.032,d,0,.018,0,'skin');
    drawer(k,w+.067,h+.029,.060,0,h*.55,d/2);
    return;
  }
  if(profile==='bedroll'){
    if(n<=0xA56)box(.72,.061,1.54,0,.039,0,'linen',.026);
    else{
      beam([-.39,.16,0],[.39,.16,0],.171,'linen',.171,high?18:9);
      for(const x of [-.23,.22])cylinder(k,.051,.356,.051,x,.172,0,'rope');
    }
    return;
  }
  if(profile==='bed'){
    const w=n>=0xA5E?1.28:1.12,d=1.85,rail=.43;
    box(w,.193,d,0,rail,0,'skin',.016);
    for(const x of [-w*.45,w*.45])for(const z of [-d*.44,d*.44]){
      const height=z<0?.98:.51;
      box(.102,height,.102,x,height/2,z,'skin',.014);
      if(z<0)ball(x,height+.046,z,.079,.054,.077,'trim',true,true);
    }
    box(w,.42,.09,0,.746,-d*.44,'skin',.014);
    const ticking=n>=0xA5C?'linen':'hide';
    box(w-.094,.176,d-.17,0,.592,0,'linen',.036);
    box(w-.093,.072,d*.72,0,.680,d*.117,ticking,.029);
    box(w-.15,.112,.348,0,.719,-.56,'linen',.037);
    if(high)for(const x of [-.44,-.25,-.06,.16,.36]){
      rod([[x,.702,.77],[x+.024,.707,.382],[x-.012,.731,.023]],.011,ticking);
    }
    return;
  }
  const armoire=profile==='armoire', dresser=profile==='dresser';
  const h=armoire?1.73:dresser?.92:1.19,w=armoire?.90:.78,d=.51;
  for(const x of [-w*.43,w*.43])for(const z of [-d*.37,d*.37])box(.101,.22,.105,x,.111,z,'skin',.011);
  for(const x of [-w/2,w/2]){
    box(.070,h-.12,d,x,(h+.12)/2,0,'skin',.012);
    box(.020,h*.65,d*.80,x*1.09,h*.54,0,'skin',.012);
  }
  box(w,h-.18,.056,0,(h+.15)/2,-d/2,'skin');
  box(w+.145,.095,d+.13,0,h+.010,0,'skin',.020);
  box(w+.124,.062,d+.100,0,h+.077,0,'skin',.014);
  box(w+.079,.091,d+.065,0,.192,0,'skin',.016);
  if(armoire){
    if(item.open){
      for(const y of [.423,.853,1.21])box(w,.058,d,0,y,0,'skin',.008);
      for(const x of [-w/2,w/2]){
        box(.073,h*.82,w*.426,x,h*.55,d/2+w*.195,'skin',.013);
        box(.019,h*.64,w*.31,x*.94,h*.55,d/2+w*.195,'skin');
        ball(x,h*.57,d/2+w*.41,.026,.033,.034,'bronze',true,true);
      }
    }else for(const x of [-w*.25,w*.25]){
      box(w*.49,h*.83,.048,x,h*.54,d/2,'skin');
      for(const off of [-1,1])box(w*.39,h*.31,.034,x,h*.55+off*.333,d/2+.033,'skin',.012);
      ball(x*.32,h*.57,d/2+.072,.028,.028,.020,'bronze',true,true);
    }
  }else{
    const count=dresser?3:4;
    for(let i=0;i<count;i++)drawer(k,w-.066,(h-.29)/count-.012,.070,0,.232+(i+.5)*(h-.29)/count,d/2);
    if(dresser){
      for(const x of [-.29,.29])box(.050,.62,.045,x,h+.355,-d*.38,'skin',.010);
      const g=new THREE.SphereGeometry(1,high?18:12,high?14:8).toNonIndexed();
      g.scale(.319,.376,.031);
      k.put(g,'skin',[0,h+.525,-d*.36]);
      const mirror=new THREE.SphereGeometry(1,high?18:12,high?14:8).toNonIndexed();
      mirror.scale(.278,.333,.022);
      k.put(mirror,'mirror',[0,h+.525,-d*.36+.022]);
    }
  }
}

export function torch(k,item){
  const {box,beam,ball,rod,move,high}=k;
  const name=item.profile;
  move(facing(item));
  if(name==='candelabra'){
    const h=1.56;
    lathe(k,[[0,0],[.160,0],[.175,.037],[.128,.073],[.071,.105],[.030,.159],[0,.159]],0,0,0);
    beam([0,.14,0],[0,h,0],.031,'skin',.026,high?14:8);
    for(const [x,d] of [[0,0],[-.26,.042],[.26,-.042]]){
      const y=x?h-.20:h;
      if(x)rod([[0,y-.45,0],[x*.56,y-.28,d*.52],[x,y,d]],.027,'skin');
      lathe(k,[[0,0],[.053,0],[.057,.029],[.046,.057],[0,.057]],x,y,d);
      beam([x,y+.04,d],[x,y+.246,d],.024,'wax',.019,high?10:7);
      ball(x,y+.267,d,.017,.045,.018,'flame',true,true);
    }
    return;
  }
  if(name==='lantern post'){
    beam([0,0,0],[0,2.30,0],.054,'timber',.046,high?12:7);
    beam([0,2.15,0],[.49,2.47,0],.045,'timber',.041);
    box(.14,.051,.145,.42,2.435,0,'hinge');
    return;
  }
  if(name==='torch'){
    beam([0,0,0],[0,1.03,0],.027,'timber',.042,high?12:6);
    lathe(k,[[.028,0],[.076,.11],[.069,.186],[.020,.188]],0,.95,0,'bronze');
    ball(0,1.15,0,.070,.121,.065,'flame',true,true);
    return;
  }
  box(.121,.546,.033,0,.321,-.080,'skin',.018);
  for(const y of [.102,.512])ball(0,y,-.053,.026,.024,.014,'steel',true,true);
  rod([[0,.19,-.07],[.04,.18,.087],[.16,.23,.155]],.024,'skin');
  if(name==='wall torch'&&item.lit){
    beam([.133,.191,.122],[.305,.501,.19],.042,'timber',.048,high?12:8);
    ball(.30,.563,.20,.059,.137,.061,'flame',true,true);
    if(high)ball(.303,.688,.206,.032,.073,.031,'flame',true,true);
  }else{
    lathe(k,[[.014,0],[.07,.020],[.079,.065],[.058,.082]],.154,.231,.155,'bronze');
    if(item.lit){
      beam([.154,.308,.155],[.154,.493,.155],.027,'wax',.019,high?12:8);
      ball(.154,.523,.155,.027,.063,.022,'flame',true,true);
    }
  }
}

function bowl(k,r,h,role,contents=null){
  const ring=[[0,0],[r*.58,0],[r*.67,h*.17],[r*.92,h*.69],[r,h*.87],
    [r*.98,h],[r*.91,h],[r*.80,h*.65],[r*.60,h*.28],[0,h*.28]];
  lathe(k,ring,0,0,0,role);
  if(contents)cylinder(k,r*.83,h*.035,r*.83,0,h*.71,0,contents);
}

export function household(k,item){
  const {box,beam,ball,rod,move,high,random,poly,put}=k;
  const name=item.profile,n=item.phase,phase=n%5;
  const turn=item.diagonal<0?1:0;
  move(turn);
  if(/^(fork|knife|spoon|silverware)$/.test(name)){
    const amount=name==='silverware'?2:1;
    for(let i=0;i<amount;i++){
      move(turn,i*.137,0,-i*.057);
      const type=name==='silverware'?(i?'spoon':'fork'):name;
      beam([-.22,.018,0],[.105,.028,0],.015,'skin',.015,high?9:5);
      if(type==='fork'){
        box(.10,.026,.081,.128,.027,0,'skin',.009);
        for(const z of [-.035,0,.035])beam([.137,.028,z],[.245,.035,z],.010,'skin',.004,high?8:5);
      }else if(type==='knife'){
        box(.267,.027,.051,.172,.030,.009,'skin',.013);
        beam([-.261,.023,0],[-.012,.029,0],.023,'trim',.020,high?9:6);
      }else{
        ball(.18,.031,0,.098,.017,.062,'skin');
      }
    }
    return;
  }
  if(/pan|^pot$|dirty pot|kettle|cauldron/.test(name)){
    const flat=/pan/.test(name),r=name==='cauldron'?.245:.184,h=flat?.062:name==='cauldron'?.270:.170;
    bowl(k,r,h,'skin',name.includes('dirty')?'crust':null);
    if(flat)beam([r*.90,.043,0],[r*1.91,.083,.01],.024,'skin',.015,high?9:6);
    else{
      rod([[-r,.108,0],[-r*.67,h+.13,0],[0,h+.19,0],[r*.68,h+.13,0],[r,.107,0]],.016,'skin');
      if(name==='kettle')beam([-.145,.104,0],[-.247,.225,0],.035,'skin',.025,high?12:7);
    }
    if(name==='cauldron'){
      for(const x of [-.21,.21])beam([x,.005,-.20],[x,.76,.19],.019,'steel',.018);
      beam([-.215,.76,.19],[.22,.76,.19],.026,'steel',.021);
      rod([[0,.75,.19],[0,.55,.11],[0,h+.18,0]],.015,'steel');
    }
    return;
  }
  if(/bottle|^jug|jugs|^pitcher|glass pitcher|^milk$|jar of honey/.test(name)){
    const many=/^(bottles|jugs)/.test(name),count=many?(n%4===0?4:n%2===0?3:2):1;
    const bottle=name.includes('bottle'),r=bottle?.080:.116,h=bottle?.354:.292;
    const body=[[0,0],[r*.68,0],[r*.93,.02],[r,h*.16],[r,h*.59],[r*.92,h*.66],
      [r*.54,h*.75],[r*.43,h*.91],[r*.54,h*.96],[r*.48,h],[r*.33,h],[r*.32,h*.92]];
    for(let i=0;i<count;i++){
      const x=(i%2-(count>1?.5:0))*r*2.18,z=Math.floor(i/2)*r*2.14-(count>2?r*.80:0);
      lathe(k,body,x,0,z);
      if(bottle)lathe(k,[[0,0],[r*.40,0],[r*.4,.027],[0,.027]],x,h*.978,z,'cork');
      else if(name!=='jar of honey'){
        rod([[x+r*.76,h*.67,z],[x+r*1.42,h*.59,z],[x+r*1.41,h*.30,z],[x+r*.90,h*.23,z]],.017,'skin');
        if(name.includes('pitcher'))beam([x-r*.4,h*.94,z],[x-r*.87,h*.99,z],.027,'skin',.015,high?8:5);
      }
      if(bottle&&high&&name.includes('wine')){
        cylinder(k,r*1.018,.085,r*1.018,x,h*.42,z,'paper');
      }
    }
    return;
  }
  if(/mug|goblet/.test(name)){
    const gob=name==='goblet';
    if(gob){
      lathe(k,[[0,0],[.093,0],[.086,.022],[.039,.034],[.018,.066],[.026,.124],[.050,.151],
        [.072,.208],[.077,.239],[.068,.240],[.061,.209],[.028,.169],[0,.156]],0,0,0);
    }else{
      bowl(k,.081,.148,'skin',name.endsWith('ale')?'ale':null);
      rod([[.071,.11,0],[.126,.110,0],[.131,.062,0],[.070,.040,0]],.017,'skin');
    }
    return;
  }
  if(/^(tray|bushel|basket|fruit basket|plate|dirty plate|plate of food|bowl of flour|stew)$/.test(name)){
    if(name==='tray'){
      box(.51,.048,.44,0,.027,0,'skin',.016);
      for(const x of [-.25,.25])box(.043,.086,.46,x,.055,0,'rim',.011);
      for(const z of [-.22,.22])box(.50,.086,.042,0,.055,z,'rim',.011);
      return;
    }
    const basket=/basket|bushel/.test(name),stew=name==='stew';
    const h=basket?.236:stew?.064:name==='bowl of flour'?.112:.042;
    bowl(k,basket?.233:stew?.122:.191,h,'skin',name==='bowl of flour'?'linen':name==='dirty plate'?'crust':stew?'ale':null);
    if(basket){
      for(const x of [-.19,.19])rod([[x,.126,0],[x*1.27,.176,0],[x,.199,0]],.021,'rope');
      if(name==='fruit basket')for(let i=0;i<8;i++){
        const a=i*2.399,r=Math.sqrt(i/8)*.165;
        ball(Math.sin(a)*r,.215+random(i)*.053,Math.cos(a)*r,.064,.058,.060,['fruit','leaf','ale'][i%3],false,true);
      }
    }else if(name==='plate of food'){
      for(let i=0;i<4;i++){
        const angle=i*2.4,d=.038+.043*random(i);
        ball(Math.sin(angle)*d,.051+random(i)*.012,Math.cos(angle)*d,.052,.019,.042,['leaf','roast','ale','linen'][i],true,true);
      }
    }
    return;
  }
  if(/wooden box|metal box|small crate|metal chest/.test(name)){
    const chest=name!=='small crate',metal=name.startsWith('metal'), w=.48,d=.34,h=.25;
    box(w,h,d,0,h/2,0,'skin',.023);
    if(chest){
      const points=[];
      for(let i=0;i<=12;i++){
        const angle=i/12*Math.PI;
        points.push([d/2*Math.cos(angle),h+Math.sin(angle)*.103]);
      }
      move(turn+1);poly(points,[],w,'skin');move(turn);
      for(const x of [-.158,.158])rod([[x,.073,d*.52],[x,h,d*.53],[x,h+.105,0],[x,h,-d*.52],[x,.07,-d*.51]],.023,metal?'steel':'trim');
      box(.056,.080,.025,0,h-.029,d*.53,'bronze');
    }else{
      for(const x of [-.215,.215])box(.049,.216,.348,x,.133,0,'trim');
      for(const y of [.065,.166])box(.45,.019,.013,0,y,.177,'joints',.003);
    }
    return;
  }
  if(/waterskin|belt pouch/.test(name)){
    ball(0,.095,0,.139,.094,.122,'skin');
    const angle=name==='waterskin'?1:0;
    beam([.053,.124,.041],[.140,.195,-.024],.044,'skin',.033,high?12:6);
    rod([[.112,.153,-.026],[.134,.195,.034],[.113,.175,.065]],.011,'rope');
    if(angle)ball(.145,.197,-.027,.044,.032,.031,'cork',true,true);
    return;
  }
  food(k,item);
}

function food(k,item){
  const {ball,beam,box,rod,high,random,poly,move}=k;
  const name=item.profile,n=item.phase;
  if(/^(apple|pear|peach|acorn)$/.test(name)){
    const pear=name==='pear',acorn=name==='acorn';
    ball(0,.112,0,.105,.103,.105,'skin');
    if(pear)ball(0,.219,0,.068,.102,.068,'skin');
    if(acorn)ball(0,.191,0,.110,.054,.110,'cork',true,true);
    beam([0,pear?.29:.20,0],[.031,pear?.355:.26,.025],.012,'cork',.008,high?8:5);
    if(high&&!acorn)ball(.045,pear?.286:.215,-.021,.050,.013,.028,'leaf');
    return;
  }
  if(name==='grapes'){
    for(let i=0;i<15;i++){
      const a=i*2.39,r=.12*Math.sqrt(i/15);
      ball(Math.sin(a)*r,.055+random(i+9)*.145,Math.cos(a)*r,.047,.042,.043,'skin',false,true);
    }
    beam([.023,.153,-.05],[.095,.240,-.071],.014,'leaf',.009,high?8:5);
    return;
  }
  if(/^(fish|raw fish steak|fish steak)$/.test(name)){
    if(name!=='fish'){ball(0,.046,0,.154,.042,.097,'skin');ball(-.031,.070,.02,.104,.016,.053,'linen');return;}
    ball(-.030,.060,0,.229,.062,.106,'skin');
    const tail=box;
    tail(.121,.037,.183,.245,.024,0,'fin',.012);
    tail(.101,.028,.074,-.009,.026,.084,'fin',.010);
    ball(-.190,.087,.029,.023,.017,.015,'eye',true,true);
    if(high)for(let i=0;i<6;i++)beam([-.104+i*.047,.109,-.037],[-.085+i*.047,.110,.043],.006,'fin',.004,6);
    return;
  }
  if(/eggs/.test(name)){
    const count=name==='eggshells'?3:name==='eggs'?2:1;
    for(let i=0;i<count;i++){
      const x=(i-(count-1)/2)*.14;
      ball(x,.033,0,.065,name==='fried eggs'?.023:.048,.058,'linen');
      if(name==='fried eggs')ball(0,.055,0,.037,.028,.035,'ale');
      if(name==='eggshells')ball(x,.030,0,.037,.022,.034,'skin',true,true);
    }
    return;
  }
  if(/bread|cake|muffin|cheese/.test(name)){
    if(name.includes('wedge')){
      move(item.diagonal<0?1:0);
      poly([[-.157,0],[.152,0],[-.090,.159]],[],.201);
      for(const x of [-.064,.012])ball(x,.032,.098,.021,.019,.010,'crust',true);
    }else if(/cake|wheel/.test(name)){
      cylinder(k,.195,.145,.195,0,.083,0);
      if(name==='cake'){
        cylinder(k,.198,.035,.198,0,.169,0,'linen');
        for(let i=0;i<6;i++){
          const a=i*Math.PI/3;ball(Math.sin(a)*.149,.197,Math.cos(a)*.149,.029,.024,.027,'fruit',true,true);
        }
      }
    }else{
      const amount=name==='bread'?2:name==='muffins'?3:1;
      for(let i=0;i<amount;i++){
        const x=(i-(amount-1)/2)*.133;
        ball(x,.071,i%2*.095,name==='bread'?.131:.071,.070,.080,'skin');
        if(high&&name==='bread')for(const d of [-.048,0,.048])beam([x+d,.138,-.021],[x+d+.022,.134,.063],.009,'crust',.005,6);
      }
    }
    return;
  }
  if(/bacon|ribs|sausage|roast pig|bird|ham/.test(name)){
    const full=name==='roast pig',bird=/bird/.test(name),bacon=/bacon/.test(name),ribs=/ribs/.test(name);
    if(bacon||ribs){
      const x=bacon&&name.includes('slice')?.204:.254,z=bacon?.059:.119;
      box(x,.052,z,0,.036,0,'skin',.021);
      if(high||ribs)for(let i=0;i<4;i++)box(x*.86,.011,.012,0,.060,(i-1.5)*z*.208,'fat',.006);
    }else if(name==='sausage'){
      rod([[-.16,.056,.041],[-.08,.059,-.039],[.049,.062,-.054],[.142,.053,.024]],.041,'skin');
    }else{
      const scale=full?1.74:1;
      ball(0,.083*scale,0,.171*scale,.080*scale,.114*scale,'skin');
      ball(.142*scale,.084*scale,0,.075*scale,.058*scale,.067*scale,'skin');
      if(full)ball(.221*scale,.082*scale,0,.034*scale,.037*scale,.046*scale,'crust',true,true);
      for(const z of [-.088,.088]){
        beam([-.073*scale,.075*scale,z*scale],[-.175*scale,.043*scale,z*(full?2.1:1.54)],bird?.048:.036,'skin',.023,high?12:7);
      }
    }
    return;
  }
  throw new Error(`Unmapped food ${name} ${n.toString(16)}`);
}
