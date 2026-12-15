import * as THREE from 'three';
import { lathe } from '../orthographic-0652-0a5f/furniture.mjs';
import { props } from '../orthographic-0652-0a5f/props.mjs';
import { smallObjects } from '../orthographic-0a60-0e53/details.mjs';
import { ring } from './decor.mjs';

const tau=2*Math.PI;
const axis=item=>item.axes[0]==='z'?1:0;

export function wheel(k,x,y,z,r,role='iron',plane='xy',spokes=8){
  ring(k,r,r*.075,x,y,z,role,plane);
  const profile=plane==='xy'?a=>[x+Math.cos(a)*r,y+Math.sin(a)*r,z]:
    plane==='yz'?a=>[x,y+Math.sin(a)*r,z+Math.cos(a)*r]:
    a=>[x+Math.cos(a)*r,y,z+Math.sin(a)*r];
  for(let i=0;i<spokes;i++){
    const v=profile(tau*i/spokes);
    k.beam([x,y,z],v,r*.042,role,r*.055,k.high?9:5);
  }
  k.ball(x,y,z,r*.183,r*.183,r*.184,'trim',true);
}

function gear(k,x,y,z,r,role='steel'){
  const teeth=k.high?14:10;
  ring(k,r*.82,r*.16,x,y,z,role);
  for(let j=0;j<teeth;j++){
    const a=j*tau/teeth;
    k.box(r*.27,r*.146,r*.27,x+Math.cos(a)*r,y,z+Math.sin(a)*r,role,.004);
  }
}

function frame(k,width,height,depth,hollow=false){
  const {box,beam,high}=k;
  for(const x of [-width*.46,width*.46]){
    box(.074,height,.091,x,height/2,-depth*.33,'timber',.014);
    beam([x,.038,depth*.53],[x,height*.69,-depth*.28],.041,'timber',.032,high?9:6);
  }
  for(const y of [height*.173,height*.924]){
    box(width,.071,.078,0,y,-depth*.31,'trim',.008);
  }
  if(!hollow)box(width*.89,.062,depth,0,height*.39,0,'timber');
}

export function fixtures(k,item){
  const {box,beam,ball,move,rod,poly,high,random}=k;
  const p=item.profile,n=item.phase,turn=axis(item);
  move(turn);
  if(p==='spinning wheel'){
    const r=.425,w=.91;
    frame(k,w,.622,.49,true);
    beam([-.024,.389,0],[.031,.795,0],.034,'timber',.026);
    wheel(k,.139,.686,.095,r,'timber','xy',high?14:9);
    beam([.143,.687,-.081],[.143,.686,.223],.047,'steel',.036,high?11:7);
    ring(k,.198,.015,-.209,.291,.089,'rope','xy');
    box(.306,.048,.180,-.198,.113,.146,'timber',.010);
    return;
  }
  if(p==='upright loom'){
    const h=1.72,w=1.05;
    frame(k,w,h,.84,true);
    for(const y of [.32,h-.20])beam([-.495,y,.050],[.495,y,.050],.049,'timber',.041,high?12:7);
    const count=high?28:16;
    for(let i=0;i<count;i++){
      const x=(i/(count-1)-.5)*.839;
      beam([x,.347,.066],[x,h-.212,.061],.005,'string',.004,6);
    }
    const end=[.82,1.05,1.29][n%3];
    box(.847,end-.355,.021,0,(end+.355)*.50,.085,'linen',.005);
    box(.865,.060,.091,0,end,.051,'timber');
    if(high)for(const x of [-.518,.523])ball(x,end,.079,.038,.030,.035,'trim',true,true);
    return;
  }
  if(p==='loom bench'){
    for(const x of [-.39,.39])for(const z of [-.163,.163])beam([x,.003,z],[x*.94,.411,z],.035,'timber',.034,high?9:5);
    for(let i=0;i<5;i++)box(.864,.067,.086,0,.423,(i-2)*.090,'timber',.009);
    return;
  }
  if(p==='globe'){
    const r=.277;
    lathe(k,[[0,0],[.173,0],[.188,.040],[.118,.083],[.044,.158],[.037,.354],[.093,.375],[0,.379]],0,0,0,'timber');
    ball(0,.641,0,r,r,r,'globe',false);
    ring(k,r+.029,.017,0,.643,0,'brass','xy');
    ring(k,r+.019,.017,0,.642,0,'brass','xz');
    return;
  }
  if(p==='clock'||p==='clock frame'){
    const h=1.173,w=.432;
    frame(k,w,h,.198,true);
    box(w-.047,h-.071,.032,0,h*.5,-.118,'timber');
    box(w+.030,.068,.245,0,h+.006,-.053,'trim',.013);
    if(p==='clock'){
      ball(0,h*.754,.034,.153,.148,.030,'linen',false,true);
      ring(k,.146,.012,0,h*.754,.059,'brass','xy');
      for(let j=0;j<12;j++){
        const a=j*tau/12;
        ball(Math.sin(a)*.112,h*.754+Math.cos(a)*.113,.069,.009,.010,.008,'ink',true,true);
      }
      beam([-.003,h*.744,.075],[.064,h*.806,.075],.010,'iron',.006);
      beam([.002,h*.753,.076],[-.059,h*.858,.075],.007,'iron',.005);
      ball(.013,h*.323,.032,.048,.053,.017,'brass',true,true);
    }else for(const x of [-.171,.171])box(.037,h*.82,.083,x,h*.48,.027,'trim');
    return;
  }
  if(p==='dress form'||p==='training dummy'){
    const h=p==='dress form'?1.44:1.73;
    lathe(k,[[0,0],[.149,0],[.153,.035],[.107,.060],[.034,.095],[0,.10]],0,0,0,'trim');
    beam([0,.078,0],[0,h,0],.031,'timber',.025,high?11:6);
    if(p==='dress form'){
      lathe(k,[[0,.55],[.192,.55],[.198,.704],[.137,.88],[.161,1.049],[.177,1.165],
        [.118,1.246],[.059,1.284],[.056,1.354],[0,1.384]],0,0,0,'hide');
      if(high)rod([[0,.62,.169],[0,.872,.133],[0,1.113,.173],[0,1.240,.106]],.009,'thread');
    }else{
      beam([-.441,h-.192,0],[.413,h-.192,0],.042,'timber',.036);
      ball(0,h*.688,0,.188,.316,.128,'linen',false);
      ball(0,h-.13,0,.103,.121,.097,'linen',true);
      for(const x of [-.146,.145])beam([x,h*.739,0],[x*1.89,h*.854,0],.053,'linen',.023,high?10:6);
      for(const y of [h*.45,h*.592])ring(k,.132,.015,0,y,0,'rope');
    }
    return;
  }
  if(p==='anvil'){
    box(.539,.375,.416,0,.185,0,'timber',.018);
    const outline=[[-.365,.409],[.285,.409],[.297,.478],[.402,.521],[.462,.58],[.215,.594],[-.408,.594],[-.408,.52],[-.291,.494]];
    poly(outline,[],.271,'skin');
    box(.359,.123,.333,-.044,.430,0,'skin',.016);
    return;
  }
  if(p==='forge'){
    const h=.602,r=.367;
    lathe(k,[[0,0],[r*.90,0],[r,.071],[r,h*.84],[r*.98,h],[r*.80,h],[r*.73,h*.83],[r*.62,h*.33],[0,.18]],0,0,0,'cave');
    for(const y of [.16,.308,.457])ring(k,r,.021,0,y,0,'mortar');
    for(let i=0;i<(high?17:10);i++){
      const a=i*2.399,s=.278*Math.sqrt(i/17);
      ball(Math.cos(a)*s,h-.075+random(i)*.070,Math.sin(a)*s,.060,.049,.054,i%3?'ember':'charcoal',true,true);
    }
    return;
  }
  throw Error(`Fixture ${p}`);
}

export function hardware(k,item){
  const {box,beam,ball,move,rod,high}=k;
  const p=item.profile,n=item.phase,turn=axis(item);
  move(turn);
  if(p==='gears'||p==='axle with gears'||p==='clock parts'||p==='axle'){
    if(p.includes('axle'))beam([-.233,.085,0],[.227,.085,0],.032,'skin',.027,high?13:7);
    if(p!=='axle')for(const x of [-.123,.130]){
      gear(k,x,.050,0,p==='clock parts'?.068:.093,'steel');
      if(high)ball(x,.084,0,.027,.023,.026,'brass',true,true);
    }
    return;
  }
  if(p==='hinge'||p==='fitting'||p==='switch'){
    box(.157,.112,.047,0,.080,0,'skin',.013);
    if(p==='hinge')beam([-.084,.112,0],[.087,.111,0],.019,'skin',.018,high?13:8);
    else box(.045,.099,.075,0,.099,.025,'steel',.010);
    if(high)for(const x of [-.051,.051])ball(x,.118,.028,.011,.014,.012,'brass',true,true);
    return;
  }
  if(p==='springs'){
    for(const x of [-.070,.068]){
      const wire=[];
      for(let i=0;i<31;i++){
        const a=i*tau/7;
        wire.push([x+Math.cos(a)*.037,.020+i*.006,Math.sin(a)*.039]);
      }
      rod(wire,.008,'skin');
    }
    return;
  }
  if(p==='sextant'||p==='sextant parts'){
    const points=[];for(let i=0;i<=12;i++){const a=.10+i*.089;points.push([.22*Math.cos(a),.027,.22*Math.sin(a)]);}
    rod(points,.017,'brass');
    for(const sweep of [.115,1.186])beam([0,.019,0],[.217*Math.cos(sweep),.022,.217*Math.sin(sweep)],.013,'brass',.010);
    ball(0,.04,0,.030,.028,.034,'steel',true);
    return;
  }
  const lever=p==='lever',tilt=n%3===0?-.19:n%3===1?.005:.19;
  box(.248,.113,.199,0,.056,0,'skin',.018);
  box(.157,.117,.102,0,.129,0,'steel',.016);
  beam([0,.145,.011],[lever?tilt:.13,lever?.427:.26,0],.018,'skin',.014,high?11:6);
  if(high||lever)ball(lever?tilt:.13,lever?.423:.26,0,.029,.033,.030,'trim',true,true);
}

export function handtools(k,item){
  const {box,beam,ball,move,rod,poly,high,random}=k;
  const p=item.profile,n=item.phase,turn=axis(item);
  move(turn);
  if(p==='nails'){
    for(let i=0;i<6;i++){
      const a=i*2.399,x=Math.cos(a)*.091,z=Math.sin(a)*.080;
      beam([x,.020,z],[x+Math.cos(a+.65)*.081,.022,z+Math.sin(a+.65)*.085],.007,'skin',.003,high?9:6);
      ball(x,.024,z,.015,.009,.014,'skin',true,true);
    }
    return;
  }
  if(p==='horse shoes'){
    const arch=[];
    for(let j=0;j<=20;j++){
      const a=.42+j*.272;arch.push([.080*Math.cos(a),.018,.115*Math.sin(a)]);
    }
    rod(arch,.016,'skin');return;
  }
  if(/plane/.test(p)){
    box(.336,.065,.102,0,.037,0,'skin',.011);
    box(.061,.079,.075,-.044,.085,.014,'steel',.005);
    rod([[.099,.050,0],[.121,.102,0],[.075,.135,0],[.019,.110,0]],.016,'skin');
    if(high)for(const x of [-.122,.106])box(.019,.030,.014,x,.086,.026,'brass',.004);
    return;
  }
  if(/saw/.test(p)){
    box(.339,.024,.084,.065,.030,0,'steel',.007);
    box(.135,.058,.071,-.170,.035,0,'timber',.018);
    for(let j=0;j<(high?14:8);j++){
      const count=high?14:8;
      beam([-.092+j*.314/count,.025,.039],[-.089+j*.314/count,.020,.055],.006,'steel',.003,5);
    }
    return;
  }
  if(p==='tongs'){
    rod([[-.125,.017,-.042],[-.039,.028,-.023],[.087,.040,-.012],[.155,.041,-.065]],.012,'steel');
    rod([[-.127,.017,.040],[-.028,.031,.023],[.060,.045,.009],[.154,.043,.059]],.012,'skin');
    ball(-.030,.049,0,.019,.015,.018,'steel',true,true);return;
  }
  if(/wooden spoon|rolling pin/.test(p)){
    beam([-.165,.021,0],[.063,.040,0],.022,'skin',.018,high?12:7);
    if(p==='rolling pin'){
      beam([-.111,.042,0],[.112,.042,0],.050,'skin',.045,high?13:7);
      beam([-.193,.043,0],[.188,.043,0],.023,'trim',.021,high?10:6);
    }else ball(.101,.036,0,.086,.025,.052,'skin',false);
    return;
  }
  if(p==='flour sifter'){
    lathe(k,[[0,0],[.107,0],[.110,.099],[.104,.111],[.087,.111],[.084,.026],[0,.026]],0,0,0,'steel');
    rod([[.096,.033,0],[.164,.037,0],[.165,.092,0],[.104,.094,0]],.014,'skin');return;
  }
  if(p==='forged metal'){
    for(let i=0;i<3;i++)ball((i-1)*.078,.029,(i%2)*.064,.062,.030,.051,'skin',true);
    return;
  }
  const curved=['inshave','scorp'].includes(p),count=p==='chisels'?2:1;
  for(let i=0;i<count;i++){
    const z=i*.088;
    if(curved)rod([[-.11,.033,z-.05],[-.069,.058,z],[.030,.051,z+.051],[.084,.035,z-.011]],.021,'steel');
    else box(.139,.015,.037,.076,.038,z,'steel',.005);
    beam([-.154,.030,z],[-.007,.038,z],.022,'timber',.017,high?11:7);
    if(high)ball(-.016,.044,z,.024,.020,.021,'brass',true,true);
  }
}

export function inkOrGame(k,item){
  const {box,ball,beam,rod,move,high}=k;
  const p=item.profile;
  move(axis(item));
  if(item.form==='game'){
    if(p==='game board'||p==='mahjong game'){
      box(.549,.045,.550,0,.024,0,'timber',.012);
      if(p==='game board')for(let i=0;i<8;i++)for(let j=0;j<8;j++){
        box(.061,.006,.061,(i-3.5)*.061,.052,(j-3.5)*.061,(i+j)%2?'linen':'ink',0);
      }else{
        box(.403,.012,.414,0,.052,0,'sail',.005);
        for(let i=0;i<8;i++)box(.033,.016,.083,(i-3.5)*.043,.067,.154,'linen',.004);
      }
      return;
    }
    if(p==='dice and cup'){
      lathe(k,[[0,0],[.091,0],[.095,.026],[.113,.178],[.108,.184],[.097,.182],[.078,.035],[0,.022]],
        -.069,0,0,'leather');
      for(const z of [-.043,.053]){box(.069,.063,.070,.112,.035,z,'linen',.009);ball(.106,.069,z,.012,.006,.012,'ink',true,true);}
      return;
    }
    return smallObjects(k,{...item,profile:p==='playing cards'?'cards':p==='chess pieces'?'chessmen':p==='backgammon game'?'backgammon board':p,
      skin:p==='playing cards'?'paper':p==='chess pieces'?'iron':'timber'});
  }
  if(p==='scissors'||p.includes('feather'))return smallObjects(k,{...item,profile:p==='scissors'?'scissors':'feathers'});
  if(p==='spool of thread'){
    lathe(k,[[0,0],[.074,0],[.074,.022],[.039,.031],[.041,.130],[.077,.139],[.077,.164],[0,.164]],0,0,0,'timber');
    lathe(k,[[0,.029],[.054,.029],[.058,.127],[0,.128]],0,0,0,'wool');
    if(high)for(const y of [.048,.065,.081,.097,.119])ring(k,.058,.004,0,y,0,'linen');
    return;
  }
  if(p==='pen and ink'){
    lathe(k,[[0,0],[.060,0],[.078,.044],[.061,.104],[.045,.123],[.034,.118],[.029,.08],[0,.065]],-.067,0,0,'ink');
    beam([-.068,.066,0],[.052,.270,.035],.011,'linen',.003,high?10:6);
    ball(.054,.220,.031,.033,.061,.018,'linen',true);
    return;
  }
  if(p==='paints and brush'){
    box(.255,.019,.212,0,.014,0,'timber',.043);
    for(const [x,z,c] of [[-.081,-.045,'red'],[.06,-.051,'blue'],[-.03,.049,'brass'],[.088,.027,'emerald']]){
      ball(x,.028,z,.035,.010,.028,c,true);
    }
    beam([-.143,.039,.131],[.134,.033,-.105],.011,'timber',.009,high?8:5);
    return;
  }
  ball(0,.052,0,.111,.066,.084,'wool');
  for(const x of [-.062,.059])beam([x,.055,-.081],[-x,.071,.101],.008,'steel',.003,high?9:6);
}

export function smallMisc(k,item){
  const {box,ball,beam,rod,move,random,high}=k,p=item.profile;
  move(axis(item));
  if(p==='saddle'){
    for(const x of [-.206,.205]){
      beam([x,.009,-.214],[x*.56,.524,-.091],.029,'timber',.024,high?9:6);
      beam([x,.009,.236],[x*.57,.451,.088],.029,'timber',.024,high?9:6);
    }
    box(.342,.109,.484,0,.471,0,'hide',.043);
    for(const x of [-.153,.154]){
      ball(x,.427,-.019,.059,.109,.185,'leather',false);
      rod([[x,.452,-.087],[x,.226,-.083],[x,.212,.017],[x,.317,.022]],.012,'brass');
    }
    ball(0,.573,.148,.066,.061,.057,'timber',true);return;
  }
  if(item.form==='food'){
    if(p==='bread loaf'){
      ball(0,.079,0,.195,.092,.107,'skin');
      if(high)for(const x of [-.082,0,.082])beam([x,.159,-.042],[x+.025,.167,.059],.008,'crust',.005,6);
    }else if(/pizza|pie|cookie mix|dough bowl/.test(p)){
      lathe(k,[[0,0],[.149,0],[.184,.016],[.183,.048],[.151,.061],[0,.063]],0,0,0,'skin');
      for(let i=0;i<(high?12:8);i++){const a=i*2.399,r=.138*Math.sqrt(i/12);ball(Math.cos(a)*r,.063,Math.sin(a)*r,.019,.012,.017,
        p.includes('pizza')?i%4?'red':'leaf':'crust',true,true);}
    }else ball(0,.053,0,.125,.065,.105,'skin');
    return;
  }
  if(/Blood|potion|Eye of Newt/i.test(p)){
    lathe(k,[[0,0],[.055,0],[.079,.042],[.065,.097],[.035,.127],[.035,.175],[.046,.188],[0,.191]],0,0,0,'glass');
    ball(0,.066,0,.059,.062,.059,'fluid',false);
    return;
  }
  if(/Bone|Garlic|Ginseng|Mandrake|Dead Wood|Batwing/i.test(p)){
    const r=.11;
    beam([-r,.044,0],[r,.061,0],.019,'skin',.018,high?11:6);
    for(const x of [-r,r])ball(x,.054,0,.033,.036,.024,/bone/i.test(p)?'bone':'skin',true);
    if(/root|ginseng|garlic/i.test(p))for(const x of [-.039,.043,.090])beam([x,.060,0],[x*.68,.175,.018],.009,'leaf',.003,high?8:5);
    return;
  }
  if(/dyes|silk|wool|dirt|ash|dust|moss/i.test(p)){
    for(let i=0;i<(high?13:8);i++){
      const a=i*2.399,d=.129*Math.sqrt(i/13);
      ball(Math.cos(a)*d,.023+random(i)*.049,Math.sin(a)*d,.041,.029,.037,'skin',true);
    }
    return;
  }
  if(p==='Nox Crystal')return props(k,{...item,form:'crystals'});
  if(p==='Black Pearl'){
    ball(0,.046,0,.053,.053,.054,'skin',false);
    if(high)ball(-.018,.077,.019,.011,.009,.009,'glint',true,true);
  }else if(/Nightshade|Executioner/.test(p)){
    beam([0,.018,0],[.024,.129,0],.014,'leaf',.009,high?9:6);
    for(const x of [-.049,.047])ball(x,.067,.019,.055,.022,.035,'leaf',true);
    ball(.022,.125,0,.054,.031,.051,'skin',false);
  }else if(p==="Wyrm's Heart"){
    for(const x of [-.036,.033])ball(x,.075,.024,.066,.072,.057,'skin',true);
    beam([0,.068,.026],[0,.018,.045],.044,'skin',.008,high?9:6);
  }else{
    const count=p==='Pig Iron'?2:p==='Pumice'?3:4;
    for(let i=0;i<count;i++){
      const a=i*2.399,r=Math.sqrt(i/count)*.082;
      ball(Math.cos(a)*r,.023+random(i)*.027,Math.sin(a)*r,.038,.026,.032,'skin',true);
    }
  }
}
