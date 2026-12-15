import * as THREE from 'three';
import { plants } from '../orthographic-0a60-0e53/plants.mjs';
import { furniture as roomFurniture } from '../orthographic-0a60-0e53/interior.mjs';
import { hearth, adornment } from '../orthographic-042c-0651/model.mjs';
import { steps } from '../orthographic-0652-0a5f/architecture.mjs';
import { lathe } from '../orthographic-0652-0a5f/furniture.mjs';
import { ring } from './decor.mjs';
import { wheel } from './workshop.mjs';

const tau=2*Math.PI;
const turn=item=>item.axes[0]==='z'?1:0;
const clamp=THREE.MathUtils.clamp;
const lerp=THREE.MathUtils.lerp;

function blocks(k,item){
  const {box,ball,high,move,beam,random}=k,name=item.profile,n=item.phase;
  move(turn(item));
  const count=name==='bones'?13:14;
  if(name==='bones'||name==='skeleton'){
    const upright=name==='skeleton';
    if(!upright){
      for(let i=0;i<count;i++){
        const a=i*2.399,x=(random(i)-.5)*.48,z=(random(i+31)-.5)*.74,len=.075+random(i+3)*.128;
        beam([x,.027,z],[x+Math.cos(a)*len,.037,z+Math.sin(a)*len],.013,'skin',.010,high?8:5);
        if(high)ball(x,.027,z,.019,.017,.019,'skin',true,true);
      }
      ball(.037,.065,-.113,.075,.063,.067,'bone',false);return;
    }
    const y=.66,h=.58;
    ball(0,h+.265,.063,.097,.117,.091,'skin',false);
    for(const x of [-.031,.030])ball(x,h+.272,.136,.024,.022,.018,'ink',true,true);
    beam([0,.31,0],[0,y+.12,.019],.025,'skin',.020,high?11:6);
    for(const x of [-.116,.115]){
      beam([x*.46,.331,0],[x*.77,.139,.226],.032,'skin',.023,high?9:6);
      beam([x*.77,.139,.226],[x*.81,.034,.331],.021,'skin',.018,high?8:5);
      beam([x,.704,.008],[x*1.56,.449,-.015],.022,'skin',.017,high?10:6);
      beam([x*1.56,.449,-.015],[x*1.31,.274,.148],.017,'skin',.015,high?9:5);
      for(let i=0;i<5;i++)k.rod([[0,.675-i*.052,0],[x,.675-i*.052,.049],[x*.64,.652-i*.052,.124]],.019,'skin');
    }
    return;
  }
  for(let i=0;i<count;i++){
    const a=i*2.399,r=Math.sqrt(i/count)*.347;
    ball(Math.cos(a)*r,.016+.025*random(i),Math.sin(a)*r*.79,.090,.034,.079,'skin',true);
  }
}

export function monuments(k,item){
  const {box,beam,ball,rod,poly,move,high,random}=k;
  const p=item.profile,n=item.phase,t=turn(item);
  move(t);
  if(['bones','grave','skeleton'].includes(p))return blocks(k,item);
  if(p==='pedestal'){
    for(const [w,h,y] of [[.47,.096,.048],[.38,.113,.15],[.258,.46,.418],[.341,.08,.676]]){
      box(w,h,w,0,y,0,'skin',.024);
    }
    const cap=new THREE.ConeGeometry(.268,.214,4,1).toNonIndexed();
    cap.rotateY(Math.PI/4);
    k.put(cap,'marble',[0,.813,0]);return;
  }
  if(p==='statue'){
    const wing=n===0x1228,griffin=n===0x121C||n===0x1229;
    box(.460,.127,.449,0,.063,0,'skin',.019);
    box(.37,.075,.369,0,.160,0,'skin',.014);
    if(wing||griffin){
      ball(0,.335,.02,.142,.161,.228,'skin',true);
      ball(0,.501,.118,.097,.111,.074,'skin',true);
      for(const x of [-.103,.103]){
        const s=Math.sign(x);
        for(let j=0;j<(high?7:4);j++)beam([x,.40,j*.015],[x+s*(.115+j*.033),.57+j*.044,-.060-j*.098],.043,'skin',.003,high?8:5);
      }
    }else{
      for(const x of [-.103,.104])beam([x,.194,.041],[x*.72,.697,0],.051,'skin',.043,high?11:6);
      ball(0,.874,0,.16,.205,.124,'skin',true);
      ball(.024,1.134,0,.088,.112,.077,'skin',true);
      for(const x of [-.169,.169])beam([x,.978,0],[x*1.28,.696,.082],.049,'skin',.035,high?10:6);
      if(high)for(const x of [-.104,-.021,.062])beam([x,.654,.050],[x*.81,.931,.081],.014,'marble',.010);
    }
    return;
  }
  if(p==='altar'){
    const size=.96,d=.86,h=.41,small=item.spriteHeightPx<34;
    box(size,.127,d,0,.063,0,'skin',.017);
    box(size*.76,small?.082:.211,d*.76,0,small?.169:.232,0,'skin',.014);
    box(size,.088,d,0,small?.245:.403,0,'marble',.012);
    for(const side of [-1,1])beam([-.422,.455,side*.313],[.422,.455,side*.313],.014,'engraving',.012);
    if(n===0x120F||n>=0x1215)box(.304,.012,.258,.117,.453,.086,'blood',.010);
    return;
  }
  if(p==='stone chair'){
    box(.59,.136,.575,0,.137,0,'skin',.019);
    box(.498,.250,.477,0,.281,0,'skin',.014);
    poly([[-.30,.25],[.30,.25],[.302,.94],[.25,1.25],[-.248,1.25],[-.298,1.04]],[],.133,'skin');
    for(const x of [-.251,.251])box(.135,.246,.515,x,.478,.029,'skin',.023);
    for(const x of [-.156,0,.157])beam([x,.511,.077],[x,.997,.077],.014,'engraving',.011);
    return;
  }
  if(p==='memorial to Gwenno'&&n===0x1185){
    const w=.75,h=1.72;
    box(w,.051,.094,0,.027,0,'skin',.010);
    box(w,h,.119,0,h*.50,-.030,'skin',.017);
    for(let i=0;i<(high?48:27);i++){
      const angle=i*2.399,x=(random(i)-.5)*w*.862,y=.055+random(i+21)*h*.936;
      ball(x,y,.066+random(i+12)*.036,.032+.030*random(i+13),.044,.032,
        ['leaf','red','flower','leaf','linen'][i%5],true);
    }
    return;
  }
  const wall=p==='wall carving';
  const memorial=p==='memorial to Gwenno';
  const width=clamp(item.widthPx*.031,.304,1.187),height=clamp(item.spriteHeightPx*.030,.44,2.124);
  const base=wall?0:.175, panel=width*.84;
  const depth=wall?.118:.179;
  if(!wall){
    box(width+.094,.143,depth+.163,0,.070,0,'skin',.023);
    box(width,.073,depth+.095,0,.164,0,'marble',.010);
  }
  if(item.obelisks){
    box(panel*.72,height-base-.193,depth,0,(height+base-.193)/2,0,'skin',.028);
    const cap=new THREE.ConeGeometry(panel*.425,.223,4,1).toNonIndexed();
    cap.rotateY(Math.PI/4);k.put(cap,'skin',[0,height-.083,0]);
  }else if(item.round||memorial){
    const crown=[];
    for(let j=0;j<=12;j++){
      const a=j*Math.PI/12;crown.push([Math.cos(a)*panel*.5,Math.sin(a)*panel*.405+(height-panel*.40)]);
    }
    poly([[-panel*.5,base],[panel*.5,base],...crown],[],depth,'skin');
    for(const x of [-panel*.44,panel*.44])box(.033,height*.59,.057,x,base+height*.29,depth*.52,'marble',.006);
    if(high){
      const rim=crown.map(([x,y])=>[x*.877,y*.958+.015,depth*.58]);
      rod([[panel*.44,base+.03,depth*.58],...rim,[-panel*.44,base+.03,depth*.58]],.011,'marble');
    }
  }else{
    box(panel,height-base,depth,0,(height+base)/2,0,'skin',.020);
    if(!wall)box(panel+.072,.061,depth+.068,0,height-.012,0,'marble',.011);
  }
  const z=depth*.54,cy=(height+base)/2;
  if(wall){
    for(let i=0;i<(high?5:3);i++){
      const r=panel*(.40-.04*i);
      ring(k,r,.009+(i%2)*.005,0,cy+(i%2)*.012,z,'engraving','xy');
    }
    const count=high?10:6;
    for(let j=0;j<count;j++){
      const a=j*tau/count,dx=Math.cos(a)*panel*.35,dy=Math.sin(a)*Math.min(.322,height*.36);
      rod([[dx*.20,cy+dy*.24,z+.014],[dx*.88,cy+dy*.58,z+.015],[dx,cy+dy,z+.013]],.014,'marble');
    }
  }else{
    for(let j=0;j<(high?7:4);j++){
      const count=high?7:4,y=base+(height-base)*(.31+.37*j/count);
      const w=panel*(.46+.27*random(j+33));
      box(w,.012,.014,(random(j)-.5)*panel*.076,y,z,'engraving',.003);
    }
    if(item.double){
      for(const x of [-panel*.28,panel*.28])box(panel*.40,height*.618,depth*.88,x,base+height*.337,-.052,'marble');
    }
    if(memorial&&n===0x1185)for(let i=0;i<11;i++){
      const x=(random(i)-.5)*panel*.81,y=base+random(i+13)*height*.80;
      ball(x,y,z+.017,.044,.038,.041,i%3===0?'red':i%3===1?'leaf':'flower',true,true);
    }
  }
}

export function webs(k,item){
  const {box,beam,ball,rod,move,random,high}=k,p=item.profile;
  move(turn(item));
  const w=clamp(item.widthPx*.027,.21,1.37),h=clamp(item.spriteHeightPx*.029,.23,2.31);
  if(p==='egg case'||p==='cocoon'){
    const cocoon=p==='cocoon',y=cocoon?h*.52:.053;
    ball(0,y,0,w*.38,cocoon?h*.48:.062,w*.30,'skin',false);
    for(let i=0;i<(high?18:10);i++){
      const a=i*2.399;
      if(cocoon){
        const pts=[];
        for(let j=0;j<=14;j++){
          const t=j/14,theta=a+t*tau*.58,r=Math.sin(t*Math.PI)*w*.37;
          pts.push([Math.cos(theta)*r,h*t,Math.sin(theta)*r]);
        }
        rod(pts,.006,'linen');
      }else{
        const x=Math.cos(a)*w*.19,z=Math.sin(a)*w*.17;
        ball(x,.089,z,.034,.025,.032,'linen',true);
      }
    }
    return;
  }
  const spoke=high?(p==='small web'?8:11):(p==='small web'?6:7);
  const center=[w*(random(1)-.5)*.41,h*(.37+random(2)*.30),.017];
  const pts=Array.from({length:spoke},(_,i)=>{
    const a=i*tau/spoke,edge=1/Math.max(Math.abs(Math.cos(a))+.13,Math.abs(Math.sin(a))+.08);
    return [Math.cos(a)*w*.50*edge,h*.51+Math.sin(a)*h*.50*edge, (random(i+6)-.5)*.104];
  });
  if(item.density<.036){
    for(const tip of pts.filter((_,i)=>i%3===0)){
      rod([tip,[lerp(center[0],tip[0],.43),lerp(center[1],tip[1],.42),.065],center],.010,'skin');
    }
  }else{
    for(const tip of pts)beam(center,tip,.007,'skin',.005,high?8:5);
    const rings=high?5:4;
    for(let j=1;j<=rings;j++){
      const f=j/(rings+.1);
      const layer=pts.map(([x,y,z])=>[lerp(center[0],x,f),lerp(center[1],y,f),lerp(center[2],z,f)]);
      for(let i=0;i<spoke;i++){
        const a=layer[i],b=layer[(i+1)%spoke];
        if(high)rod([a,[(a[0]+b[0])*.5,(a[1]+b[1])*.5-.019*f,(a[2]+b[2])*.5],b],.005,'linen');
        else beam(a,b,.005,'linen');
      }
    }
  }
}

export function effects(k,item){
  const {box,beam,ball,rod,move,random,high}=k,p=item.profile,n=item.phase;
  move(turn(item));
  if(p==='moongate'){
    const q=(n-0xF6C)/4;
    ball(0,1.02,0,.427,1.02,.153,'skin',false);
    ball(0,1.02,0,.264+.052*q,.674+.072*q,.112,'portallight',false);
    return;
  }
  if(p==='blood'||p==='blood smear'){
    const count=high?14:8;
    for(let i=0;i<count;i++){
      const a=i*2.399,d=.149*Math.sqrt(i/14);
      ball(Math.cos(a)*d,.009,Math.sin(a)*d,.088+.033*random(i),.009,.075+.019*random(i+6),'skin',true);
    }
    return;
  }
  if(p==='magical sparkles'){
    const power=clamp(item.spriteHeightPx*.034,.21,2.8),base=clamp(Math.round(item.widthPx*.47),6,17),count=high?base*2:base;
    for(let j=0;j<count;j++){
      const t=j%base/(base-1),y=power*t,x=(random(j%base)-.5)*.37,z=(random(j%base+39)-.5)*.29;
      ball(x,y,z,.017+(j%3)*.005,.021,.017,j%4?'magic':'ice',true);
    }
    return;
  }
  if(p==='gas trap'){
    const width=.104+(n%5)*.086,size=Math.max(.105,width);
    const count=high?12:7;
    for(let j=0;j<count;j++){
      const a=j*2.399,r=Math.sqrt(j/count)*size*.57;
      ball(Math.cos(a)*r,size*.30+random(j)*size*.54,Math.sin(a)*r,size*.38,size*.29,size*.38,'mist',true);
    }
    return;
  }
  if(p==='magical lava rock'){
    for(const x of [-.18,.18]){
      box(.043,.86,.052,x,.435,0,'brass',.012);
      for(const y of [.07,.54,.841])beam([x,y,-.163],[x,y,.166],.020,'brass',.020,high?9:6);
    }
    box(.391,.054,.39,0,.039,0,'brass',.011);
    box(.262,.078,.261,0,.774,0,'violet',.021);
    ball(0,.899,0,.114,.125,.099,'ember',true);
    return;
  }
  const fireball=p==='fireball';
  if(p==='fire pit'){
    for(let i=0;i<9;i++){
      const a=i*tau/9;
      ball(Math.sin(a)*.303,.037,Math.cos(a)*.303,.082,.060,.085,'limestone',true);
    }
  }else if(p==='fire trap'&&n<=0x1115){
    ball(0,.212,-.063,.137,.168,.102,'limestone',true);
    for(const x of [-.042,.042])ball(x,.255,.019,.022,.026,.019,'ink',true);
  }
  const rise=fireball?.24+(n%3)*.075:p==='fire trap'?.090+(n%5)*.071:.348;
  for(let i=0;i<(high?8:5);i++){
    const a=i*2.399,r=fireball?.060:.139, x=Math.cos(a)*r,z=Math.sin(a)*r;
    if(fireball)ball(x,.120+random(i)*.12,z,.058,.083,.066,i%3?'flame':'ember',true);
    beam([x,.022,z],[x*.46+.033,rise*(.61+random(i)*.55),z*.49],.051-fireball*.014,i%3?'flame':'ember',.003,high?10:6);
  }
}

export function natural(k,item){
  const {move,box,beam,ball,rod,random,high}=k,p=item.profile,n=item.phase;
  move(turn(item));
  if(p==='strange tree')return plants(k,{...item,profile:'tree',kind:p,dry:true,sparse:false});
  if(p==='strange leaves'||p==='bush')return plants(k,{...item,profile:'hedge',kind:p,skin:'leaf'});
  if(p==='mushroom')return plants(k,{...item,profile:'mushroom',kind:p});
  if(p==='stump'){
    const h=.44,r=.172;
    lathe(k,[[0,0],[r*1.25,0],[r*.87,.151],[r*.96,h-.027],[r*.86,h],[0,h]],0,0,0,'bark');
    ball(0,h+.009,0,r*.87,.019,r*.86,'endgrain',false);
    for(let j=0;j<(high?8:5);j++){
      const a=j*2.399;
      beam([Math.cos(a)*.112,.102,Math.sin(a)*.111],[Math.cos(a)*(.269+.05*random(j)),.018,Math.sin(a)*(.278+.045*random(j))],
        .047,'bark',.010,high?9:6);
    }
    return;
  }
  if(p==='boulder'||p==='stone'){
    const r=p==='stone'?.105:.42;
    ball(0,r*.88,0,r,r*.855,r*.935,'skin',true);
    if(high&&p==='boulder')for(let i=0;i<9;i++){
      const a=i*2.399;
      ball(Math.cos(a)*.30,.29+random(i)*.21,Math.sin(a)*.29,.112,.104,.103,'marble',true,true);
    }
    return;
  }
  if(/flower|plant|potted/.test(p)){
    const hanging=p==='hanging plant',r=hanging?.173:p==='flower pot'&&n===0x11C6?.114:.213,h=r*1.66;
    lathe(k,[[0,0],[r*.59,0],[r*.69,.034],[r*.93,h*.77],[r,h*.91],[r*.98,h],[r*.86,h],[r*.68,.050],[0,.041]],0,0,0,'clay');
    if(p==='flower pot')return;
    lathe(k,[[0,h*.85],[r*.83,h*.85],[r*.83,h*.88],[0,h*.88]],0,0,0,'earth');
    if(hanging){
      rod([[0,h+.071,0],[-.106,h+.361,-.092],[-.097,h+.621,-.101],[.070,h+.652,-.099],[.114,h+.503,-.074]],.022,'iron');
    }
    for(let i=0;i<(high?15:9);i++){
      const a=i*2.399,x=Math.cos(a)*r*.95,z=Math.sin(a)*r*.91,y=h*.84+(p==='potted tree'?.61:.30)*(.36+random(i));
      beam([0,h*.78,0],[x,y,z],.013,'leaf',.007,high?7:5);
      const spike=n===0x11CA;
      ball(x,y,z,spike?.049:.065,.043,.054,i%4===0&&p!=='potted tree'&&!spike?'flower':'leaf',true);
      if(spike&&i%3===0){
        const peak=y+.20+random(i+7)*.13;
        beam([x,y,z],[x*.82,peak,z*.98],.011,'leaf',.004,high?8:5);
        for(let j=0;j<(high?6:4);j++)ball(x*.83+(j%2-.5)*.033,peak-(j*.037),z,.024,.028,.021,'violet',true);
      }
    }
    return;
  }
  if(p==='twig'){
    for(let i=0;i<4;i++){
      const a=i*.139;
      beam([-.16,.017,0],[.173, .048+i*.019,Math.sin(a)*.112],.015,'bark',.009,high?10:5);
    }
    return;
  }
  const hay=p.includes('hay');
  if(p==='sheaf of hay'||p==='hay sheave'){
    const r=.193,h=.477;
    ball(0,.171,0,r,.170,r,'skin',true);
    for(let i=0;i<(high?23:14);i++){
      const a=i*2.399,x=Math.cos(a)*r*.79,z=Math.sin(a)*r*.81;
      beam([x,.009,z],[x*.81,h+random(i)*.067,z*.82],.012,'skin',.006,high?7:5);
    }
    ring(k,r*.94,.024,0,h*.43,0,'rope');
    return;
  }
  const count=hay?(high?31:16):high?14:9;
  for(let i=0;i<count;i++){
    const a=i*2.399,r=Math.sqrt(i/count)*.292,x=Math.cos(a)*r,z=Math.sin(a)*r*.84,y=random(i+17)*.075;
    if(hay||p==='wood curls')beam([x,y,z],[x+Math.sin(a)*.079,y+.009,z+Math.cos(a)*.064],.008,'skin',.006,high?7:5);
    else ball(x,.031+y*.71,z,.042,.032,.039,i%3===0?'bone':'skin',true);
  }
}

export function scenery(k,item){
  const {box,beam,ball,poly,move,rod,high,random,put}=k;
  const p=item.profile,n=item.phase,orientation=turn(item);
  move(orientation);
  if(p==='cannon ball'||p==='cannon balls'){
    for(const [x,y,z] of p.endsWith('balls')?[[-.095,.075,.086],[.101,.075,.064],[0,.075,-.091],[0,.188,.019]]:[[0,.087,0]]){
      ball(x,y,z,.087,.087,.086,'skin',false);
    }
    return;
  }
  if(p==='cannon'){
    // Solid display geometry with an exterior-painted recess.
    const w=.468,d=.76,part=[0xE6B,0xE6E,0xE6F,0xE72,0xE8B,0xE8F,0xE90,0xE93,0xE94].includes(n);
    for(const x of (part?[.18]:[-w/2,w/2])){
      box(.116,.187,d,x,.266,.0,'timber',.014);
      if(!part||n%3===1)wheel(k,x,.241,-.03,.221,'timber','yz',high?11:7);
    }
    if(!part||n%4!==0){
      const top=[0,.545,-.45],rear=[0,.432,.267];
      beam(rear,top,.138,'steel',.103,high?20:11);
      for(const t of [.19,.62,.918]){
        const y=lerp(rear[1],top[1],t),z=lerp(rear[2],top[2],t);
        beam([0,y-.005,z+.031],[0,y+.005,z-.016],.128,'iron',.119,high?18:10);
      }
      ball(0,.548,-.451,.069,.068,.019,'ink',false,true);
    }
    return;
  }
  if(/arrow|throwing/.test(p)){
    const gathered=p==='arrows'||p.includes('fletching')||p.includes('shafts'),count=gathered?5:1;
    if(p==='throwing star'){
      const s=[];
      for(let i=0;i<12;i++){const a=i*tau/12,r=i%3===0?.146:.049;s.push([r*Math.sin(a),r*Math.cos(a)]);}
      move(orientation);poly(s,[],.021,'steel');if(high)ring(k,.035,.008,0,0,.015,'iron','xy');return;
    }
    for(let i=0;i<count;i++){
      const a=(i-(count-1)/2)*.098;
      move(orientation+(p==='throwing axe'?.13:0),a,0,0);
      const head=p==='throwing axe'?-.037:.201;
      beam([0,.031,-.222],[p==='throwing axe'?.028:0,.041,.189],.014,'timber',.011,high?10:6);
      if(!p.includes('shafts')){
        if(p==='throwing axe'){
          ball(.054,.041,.165,.106,.029,.075,'steel',true);
        }else beam([0,.038,.103],[0,.040,.27],.026,p.includes('fletching')?'red':'steel',.002,high?8:5);
      }
      if(!p.includes('throwing'))for(const x of [-.023,.023])beam([x,.036,-.213],[x*.53,.036,-.140],.014,i%2?'linen':'red',.003,high?8:5);
    }
    return;
  }
  if(/easel|canvases/.test(p)){
    const rack=p.includes('rack'),h=rack?1.442:1.64,w=rack?.69:.526;
    for(const x of [-w*.47,w*.47])beam([x,.016,.133],[x*.58,h,-.132],.035,'timber',.029,high?10:6);
    beam([0,.011,-.359],[0,h-.061,-.119],.044,'timber',.036,high?11:6);
    box(w+.143,.053,.120,0,h*.43,.047,'trim',.009);
    box(w*.95,.056,.042,0,h*.85,-.102,'timber',.008);
    if(rack||p.includes('with canvas')){
      const count=rack?3:1;for(let i=0;i<count;i++){
        const board=new THREE.BoxGeometry(w*.89,.56,.038).toNonIndexed();
        board.rotateX(-.20-i*.14);put(board,i%2?'timber':'linen',[0,h*.651,.041-i*.077]);
      }
    }
    return;
  }
  if(p==='hanging pole'){
    beam([-.403,.065,0],[-.408,.619,0],.039,'timber',.032);
    beam([-.427,.510,0],[.371,.414,0],.042,'timber',.034);
    beam([-.410,.108,0],[.312,.427,0],.034,'timber',.022);
    if(high)ball(.336,.423,0,.033,.033,.033,'steel',true,true);
    return;
  }
  if(p==='iron maiden'){
    const w=.47,h=1.62;
    const outline=[[-w*.45,.09],[w*.45,.09],[w*.53,h*.60],[w*.34,h*.835],[0,h],[-w*.35,h*.83],[-w*.56,h*.615]];
    poly(outline,[],.198,'iron');
    box(w*.82,.052,.235,0,.091,0,'steel');
    for(const x of [-w*.36,w*.36])for(const y of [.21,.475,.744,.993])ball(x,y,.107,.019,.018,.012,'steel',true,true);
    if(high)box(.042,h*.71,.019,0,h*.427,.105,'ink',.007);
    return;
  }
  if(p==='shackles'){
    for(let i=0;i<6;i++){
      const y=.068+.095*i;ring(k,.061,.014,i%2?.016:0,y,0,'skin',i%2?'xy':'yz');
    }
    return;
  }
  if(/guillotine/i.test(p)){
    const h=2.03,w=.80;
    for(const x of [-w/2,w/2]){
      box(.088,h,.074,x,h*.5,0,'timber',.013);
      box(.108,.073,.343,x,.045,.003,'timber',.012);
    }
    box(w+.123,.092,.073,0,h-.051,0,'timber',.012);
    poly([[-.274,1.21],[.270,1.34],[.272,1.514],[-.274,1.513]],[],.046,'steel');
    return;
  }
  throw Error(`Surface scenery ${p}`);
}

export function dungeon(k,item){
  const {box,beam,ball,move,poly,rod,high,random}=k,p=item.profile,n=item.phase;
  move(turn(item));
  if(p==='stone face'){
    box(.467,.520,.129,0,.31,-.044,'skin',.067);
    ball(0,.305,.043,.180,.231,.093,'skin',true);
    for(const x of [-.071,.071]){
      ball(x,.365,.112,.037,.028,.018,'ink',true,true);
      beam([x*.44,.382,.128],[x*1.5,.412,.109],.021,'marble',.017,high?9:6);
    }
    ball(.008,.304,.127,.038,.054,.049,'skin',true);
    box(.138,.041,.039,0,.205,.129,'ink',.015);
    return;
  }
  if(p==='boulder trap'){
    ball(0,.338,0,.361,.337,.359,'limestone',true);
    for(let i=0;i<(high?10:6);i++){
      const a=i*2.399;
      ball(Math.cos(a)*.26,.122+random(i)*.37,Math.sin(a)*.26,.102,.088,.093,'limestone',true);
    }
    return;
  }
  if(p.includes('spike')){
    const count=p==='floor spikes'?4:3;
    const h=n%6<2?.011:.12+(n%6)*.050;
    for(let j=0;j<count;j++){
      const x=(j-(count-1)*.5)*.192;
      box(.132,.025,.092,x,.022,0,'iron',.007);
      if(h>.06)beam([x,.026,0],[x-.026,h,0],.041,'steel',.001,high?8:5);
    }
    return;
  }
  if(p.includes('saw')){
    const r=p==='floor saw'?.250:.208;
    const slices=high?32:20,outline=[];
    for(let j=0;j<slices;j++){
      const a=j*tau/slices,d=j%2===0?r:r*.87;
      outline.push([Math.cos(a)*d,Math.sin(a)*d+(n%5<2?.011:r*.44)]);
    }
    if(n%5<2)beam([-.42,.018,0],[.42,.019,0],.009,'steel',.008,high?8:5);
    else{
      poly(outline,[],.044,'steel');
      ring(k,.048,.008,0,r*.44,.029,'iron','xy');
    }
    return;
  }
  if(p==='axe trap'){
    const h=item.spriteHeightPx>=38?1.003:.568;
    beam([-.326,h,0],[.342,h,.007],.021,'iron',.018,high?9:6);
    const a=n%4===0?-.294:n%4===1?.305:0;
    beam([0,h,0],[a,h-.578,.023],.023,'timber',.023,high?11:6);
    if(n%5>1){
      const y=h-.576;
      poly([[a-.213,y-.045],[a-.125,y+.090],[a+.034,y+.047],[a+.145,y+.090],[a+.208,y-.041],[a+.058,y-.112],[a-.079,y-.116]],
        [],.039,'steel');
    }
    return;
  }
  if(p==='dart trap'){
    box(.101,.116,.073,0,.065,0,'skin',.012);
    if(n%3!==0)beam([-.029,.064,.039],[.140,.119,.054],.011,'trim',.003,high?8:5);
    if(high)ball(.011,.086,.047,.023,.023,.014,'steel',true,true);
    return;
  }
  throw Error(`Dungeon surface ${p}`);
}

export function furniture(k,item){
  const {box,beam,ball,move,poly,rod,high,random}=k,p=item.profile,n=item.phase;
  move(turn(item));
  if(p==='bed')return roomFurniture(k,{...item,quarter:true,cloth:'linen',drape:true,damaged:false});
  if(p==='fireplace')return hearth(k,{...item,turn:turn(item),active:n===0x11EC||n===0x11EF,h:2.7,chimney:false,oven:false,
    half:n===0x11ED||n===0x11EE,narrow:false,height:Math.max(2.52,item.height)});
  if(p==='dungeon ramp')return steps(k,{...item,profile:'ramp',treadAxis:item.axes[0],turn:turn(item)},.58);
  if(p==='crumbling floor'){
    // Irregular cut-outs increase across the original Graphic sequence.
    const level=n-0x11C0;
    if(level>=4){
      const w=.579,r=level===5?.275:.193;
      const shape=new THREE.Shape([[-w,-w],[w,-w],[w,w],[-w,w]].map(([x,z])=>new THREE.Vector2(x,z)));
      const cut=Array.from({length:high?15:10},(_,i)=>{
        const a=i*tau/(high?15:10),rm=r*(.78+.26*random(i));
        return new THREE.Vector2(Math.cos(a)*rm,Math.sin(a)*rm);
      });
      shape.holes.push(new THREE.Path(cut.reverse()));
      const g=new THREE.ExtrudeGeometry(shape,{depth:.108,bevelEnabled:false});
      const uv=g.attributes.uv;
      for(let i=0;i<uv.count;i++)uv.setXY(i,.5+uv.getX(i)/1.16,.5+uv.getY(i)/1.16);
      g.rotateX(-Math.PI/2);g.translate(0,-.104,0);
      k.put(g,'skin');
      return;
    }
    const grid=5,d=1.16/grid;
    for(let j=0;j<grid;j++)for(let i=0;i<grid;i++){
      const r=Math.hypot(i-2,j-2);
      if(level>=4&&r<(level===5?1.67:1.19))continue;
      const x=(i-2)*d,z=(j-2)*d,y=-.068+(random(i+8*j)-.5)*.024*level;
      box(d-.009,.129,d-.010,x,y,z,'skin',.014);
      if(high&&level>1&&r<1.72)ball(x,y+.071,z,.048,.022,.063,'marble',true,true);
    }
    return;
  }
  if(p==='rack'){
    const w=.85,d=.81,phase=(n-0x124E)%8,h=.82;
    for(const x of phase===1||phase===0?[-.39]:[-.39,.39]){
      box(.084,h,.078,x,h/2,-.344,'timber',.009);
      beam([x,.16,d*.44],[x,h-.078,-d*.435],.040,'timber',.029,high?9:5);
    }
    if(phase!==0)for(let i=0;i<(phase>3?6:4);i++){
      const t=i/(phase>3?5:3);
      box(w*.92,.057,.071,0,lerp(.261,.671,t),lerp(.358,-.326,t),phase>3?'rope':'timber',.008);
    }
    return;
  }
  if(p==='archery butte'){
    box(.651,.642,.530,0,.333,0,'thatch',.030);
    box(.566,.554,.036,0,.343,.284,'target',.018);
    for(const y of [.10,.597])box(.670,.036,.052,0,y,.310,'timber');
    return;
  }
  if(p==='block'){
    const h=(n-0x126B)%5>=2?.104:.30;
    for(let i=0;i<5;i++)box(.78,h,.135,0,h*.5,(i-2)*.142,n===0x126F&&i%2===0?'blood':'timber',.013);
    return;
  }
  const stone=p.includes('stone'),cot=p==='cot',stool=p.endsWith('stool'),bench=p.endsWith('bench');
  const round=stool,slab=stone?'skin':'timber',w=stool?.45:bench?1.05:.87,d=cot?1.565:bench?.45:.84,h=stool?.43:bench?.39:.687;
  if(stone){
    box(w,.106,d,0,h,0,'skin',.019);
    for(const x of [-w*.32,w*.32])box(.188,h-.024,d*.83,x,h*.49,0,'skin',.015);
    if(high)for(const z of [-d*.39,.00,d*.39])box(w*.89,.017,.014,0,h+.052,z,'marble',.004);
    return;
  }
  if(round)lathe(k,[[0,0],[w*.47,0],[w*.49,.035],[w*.46,.080],[0,.080]],0,h-.045,0,slab);
  else if(cot){
    box(w,.042,d,0,h,0,'linen',.017);
    for(const x of [-w*.52,w*.52])beam([x,h,-d*.49],[x,h,d*.49],.034,'trim',.028,high?10:6);
  }else{
    const rows=p==='bamboo table'?9:6;
    for(let i=0;i<rows;i++){
      const z=(i-(rows-1)/2)*d/rows,r=p==='bamboo table'?d/rows*.447:d/rows*.469;
      if(p==='bamboo table'||p==='log table')
        beam([-w*.55,h,z],[w*.55,h,z],r,p==='bamboo table'?'reed':'timber',r*.90,high?12:7);
      else box(w,.070,d/rows-.012,0,h,z,'timber',.011);
    }
  }
  for(const x of [-w*.38,w*.38])for(const z of [-d*.369,d*.37]){
    beam([x*1.05,.024,z*1.04],[x,h-.021,z],.035,p==='bamboo table'?'reed':'timber',.030,high?10:6);
    if(high)ball(x,h-.104,z,.036,.025,.034,'trim',true,true);
  }
}

export function symbols(k,item){
  const {beam,box,move,high,poly}=k,p=item.profile,i=item.phase,orientation=turn(item);
  move(orientation);
  if(p==='holy symbol'||p==='ankh symbol'){
    ring(k,.097,.021,0,.314,0,'skin','xy');
    beam([0,.047,0],[0,.251,0],.024,'skin',.025,high?11:7);
    beam([-.132,.199,0],[.131,.199,0],.021,'skin',.022,high?11:7);
    return;
  }
  if(p==='pentagram'){
    const region=i-0xFE6;
    const points=Array.from({length:5},(_,j)=>[Math.cos(j*tau/5)*.92,Math.sin(j*tau/5)*.92]);
    const cx=(region%3-1)*.65,cz=(Math.floor(region/3)-1)*.65;
    box(.71,.018,.697,0,-.008,0,'blood',.010);
    for(let j=0;j<5;j++){
      const a=points[j],b=points[(j+2)%5];
      const line=Array.from({length:41},(_,x)=>[lerp(a[0],b[0],x/40)-cx,.006,lerp(a[1],b[1],x/40)-cz]).filter(([x,,z])=>Math.abs(x)<.356&&Math.abs(z)<.348);
      if(line.length>2)beam(line[0],line.at(-1),.013,'silver',.012,high?9:5);
    }
    return;
  }
  const patterns=[
    [[-.135,.024],[-.034,.198],[.125,.298]],
    [[-.152,.037],[.044,.273],[.087,.114],[-.079,.106]],
    [[-.143,.015],[-.049,.259],[.146,.216],[.037,.117],[.064,-.012],[-.059,.132]],
    [[-.155,.034],[.057,.252],[.024,.083],[-.058,.083],[-.077,.024],[.148,.028]],
    [[-.143,.036],[-.045,.255],[.032,.014],[.141,.202]],
  ];
  const p0=patterns[Math.floor((i-0xE5C)/3)%5]??patterns[0];
  for(let j=0;j<p0.length-1;j++)beam([...p0[j],.011],[...p0[j+1],.011],.015,'skin',.013,high?9:5);
}

export function dragonLamp(k,item){
  // Decorative wings and a glass lamp suspended by a forged-looking chain.
  const {poly,beam,ball,move,high,rod}=k;
  move(turn(item));
  for(const s of [-1,1]){
    poly([[0,.524],[s*.144,.686],[s*.339,.567],[s*.235,.547],[s*.222,.461],[s*.134,.540]],[],.044,'steel');
    rod([[0,.48,.019],[s*.101,.419,.020],[s*.157,.441,.045]],.017,'iron');
  }
  beam([0,.46,0],[0,.263,0],.013,'iron',.015,high?11:6);
  ball(0,.187,0,.091,.138,.088,'orb',false);
  ring(k,.095,.019,0,.088,.006,'brass');
}
