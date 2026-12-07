import * as THREE from 'three';
import { lathe } from '../orthographic-0652-0a5f/furniture.mjs';
import { plants } from '../orthographic-0a60-0e53/plants.mjs';
import { furniture as earlierFurniture } from '../orthographic-0a60-0e53/interior.mjs';
import { monuments } from '../orthographic-0e54-126f/dungeon.mjs';
import { ring } from '../orthographic-0e54-126f/decor.mjs';

const tau=Math.PI*2;
const turn=item=>item.axes[0]==='z'?1:0;
const clamp=THREE.MathUtils.clamp;

function slice(k,w,d,y,role){
  k.box(w,.052,d,0,y,0,role,.010);
}

function wheelShell(k,r,w,x,y,z,orientation='yz'){
  const mesh=new THREE.CylinderGeometry(r,r,w,k.high?19:10).toNonIndexed();
  if(orientation==='yz')mesh.rotateZ(Math.PI/2);
  else mesh.rotateX(Math.PI/2);
  k.put(mesh,'skin',[x,y,z]);
  ring(k,r*.91,r*.075,x+w*.51,y,z,'rimwood',orientation);
  if(k.high){
    for(let i=0;i<8;i++){
      const a=i*tau/8;
      if(orientation==='yz')k.ball(x+w*.53,y+Math.cos(a)*r*.67,z+Math.sin(a)*r*.67,.016,.017,.016,'wrought',true,true);
      else k.ball(x+Math.cos(a)*r*.67,y+Math.sin(a)*r*.67,z+w*.53,.016,.017,.016,'wrought',true,true);
    }
  }
}

export function scenery(k,item){
  const {box,beam,ball,move,high,random,poly}=k;
  const n=item.phase,variant=item.style;
  move((turn(item)+item.turn)%4);
  const plate=item.profile==='ballista'?0.63:.83;
  const rail=(len=.85,x=0,y=.089)=>box(.144,.118,len,x,y,0,'timber',.020);
  const plank=(w=.84,y=.086,count=6)=>{
    for(let i=0;i<count;i++)box(w,.104,.105,0,y,(i-(count-1)/2)*.119,'timber',.010);
  };
  if(variant==='rail'){
    const length=clamp(item.widthPx*.046,.27,1.22);
    beam([-.11,.04,-length*.43],[.11,.11,length*.43],.064,'timber',.047);
    if(high)box(.134,.027,.177,.058,.124,length*.22,'rimwood',.006);
  }else if(variant==='brace'||variant==='joint'){
    const piece=variant==='brace'?.573:.445;
    rail(piece,0,.105);
    beam([0,.058,-piece*.45],[.161,.525,.061],.067,'timber',.052);
    if(n%3===1||variant==='joint')beam([-.29,.179,-.08],[.29,.179,-.082],.057,'timber',.043);
    box(.102,.104,.105,.158,.430,.071,'rimwood',.009);
  }else if(variant==='wheel'||variant==='frame'){
    const radius=variant==='wheel'?.305:.234,w=variant==='wheel'?.142:.116;
    rail(.68,-.13,.091);
    box(.403,.104,.126,.02,.146,-.266,'timber',.017);
    wheelShell(k,radius,w,.161,radius,.052);
    beam([-.39,.121,-.31],[-.082,.535,-.093],.052,'timber',.044);
    if(variant==='frame')box(.388,.164,.415,-.206,.279,-.032,'timber',.018);
  }else if(variant==='platform'||variant==='deck'){
    plank(plate,.097,5);
    for(const x of [-plate*.39,plate*.39]){
      rail(.658,x,.059);
      if(high)for(const z of [-.255,.246])ball(x,.156,z,.022,.015,.021,'wrought',true,true);
    }
  }else{
    // A solid exterior display piece. The beam and bowl carry the silhouette.
    const raised=item.sequence%3===2;
    const y=raised?.49:.266,len=.81;
    move((turn(item)+item.turn)%4,0,.011,0);
    beam([0,.053,-.378],[.09,y,len*.57],.051,item.pale?'rimwood':'timber',.036);
    ball(.095,y+.004,.47,.121,.062,.128,'rimwood',false);
    ball(.096,y+.049,.47,.100,.018,.105,'shadow',false,true);
    if(high)box(.097,.059,.145,.033,.159,-.065,'rimwood',.008);
  }
}

function limestoneTile(k,item,cells){
  const {box,beam,move,random,high}=k,N=8,d=1.16/N;
  const active=cells.length?cells:[[3,3,1],[4,3,1],[3,4,1],[4,4,1]];
  for(const [i,j,m] of active){
    const x=(i-3.5)*d,z=(j-3.5)*d;
    const y=-.038+((i+j)%2)*.004;
    box(d+.0007,.075,d+.0007,x,y,z,m===2?'accentstone':'skin',.006);
    if(high&&m===2)beam([x-.056,.011,z+.035],[x+.048,.015,z-.032],.006,'trim',.004,6);
  }
}

export function optics(k,item){
  const {box,beam,ball,move,rod,high,random}=k,n=item.phase;
  if(item.profile==='spyglass'){
    move(turn(item));
    const ds=[[-.363,.105,0],[-.09,.118,0],[.161,.134,0],[.382,.148,0]];
    for(let i=0;i<3;i++){
      const r=.038+i*.017;
      beam(ds[i],ds[i+1],r,'brass',r*.95,high?18:10);
    }
    beam([.361,.147,0],[.400,.150,0],.073,'wrought',.070,high?18:10);
    ball(.409,.151,0,.013,.047,.046,'lens',false);
    return;
  }
  if(item.style==='foundation'){
    if(item.sliver&&n===0x1459){
      const width=.161,h=.881,d=.072;
      k.poly([[-width*.17,.04],[width*.31,.01],[width*.42,.118],[width*.52,.381],[width*.42,.603],
        [width*.29,h],[-width*.19,h*.944],[-width*.48,h*.74],[-width*.55,h*.449]],[],d,'skin');
      if(high)k.rod([[-width*.22,.120,.046],[-width*.39,.492,.048],[-width*.16,.784,.045]],.010,'accentstone');
    }else limestoneTile(k,item,item.cells);
    return;
  }
  const t=item.diagonal<0?1:0;
  move(t);
  if(item.style==='tube'||item.sliver){
    const l=clamp(item.spriteHeightPx*.029,.37,1.15);
    for(let i=0;i<3;i++){
      const a=i/3,b=(i+1)/3,r=.076+i*.012;
      beam([0,a*l*.73,a*l*.55],[0,b*l*.73,b*l*.55],r,'brass',r*.97,high?17:9);
    }
    const y=l*.73,z=l*.55;
    beam([0,y-.016,z-.013],[0,y+.024,z+.021],.113,'trim',.111,high?18:10);
    ball(0,y+.043,z+.034,.076,.038,.071,'lens',false);
    return;
  }
  if(n===0x1480){
    lathe(k,[[0,0],[.455,0],[.464,.049],[.400,.091],[.303,.101],[.283,.207],[.233,.240],[0,.243]],0,0,0,'trim');
    ball(0,.251,0,.231,.193,.212,'shadow',false);
    for(const y of [.142,.312,.402])ring(k,y>.30?.169:.399,.028,0,y,0,'brass');
    return;
  }
  limestoneTile(k,{...item,cells:[[2,3,1],[3,3,1],[4,3,1],[2,4,1],[3,4,1],[4,4,1]]},[[2,3,1],[3,3,1],[4,3,1],[2,4,1],[3,4,1],[4,4,1]]);
  move(t);
  const variant=(n-0x147F)%7;
  const lean=variant*.062, h=.408+lean*.18;
  if(variant===0||variant===2||variant===3){
    lathe(k,[[0,0],[.229,0],[.235,.058],[.183,.093],[.151,.174],[.116,.227],[0,.231]],0,0,0,'brass');
    ring(k,.168,.018,0,.158,0,'wrought');
  }
  if(variant!==3){
    for(let i=0;i<3;i++){
      const a=i*tau/3;
      beam([Math.cos(a)*.304,.03,Math.sin(a)*.252],[0,h-.045,0],.025,'timber',.021,high?11:7);
    }
    beam([0,.106,-.242],[0,h+.10,.221],.080,'brass',.100,high?18:10);
    beam([0,h+.083,.200],[0,h+.140,.288],.119,'trim',.118,high?18:10);
    ball(0,h+.150,.306,.087,.053,.079,'lens',false);
    if(high)ring(k,.091,.009,0,h-.007,.084,'wrought','xy');
  }
}

function wallVessel(k,item){
  const {box,beam,move,high}=k;
  const h=clamp(item.spriteHeightPx*.034,.52,1.84),w=item.widthPx*.036,angle=item.diagonal<0?-1:1;
  const half=clamp(w*.49,.17,.577);
  for(let i=0;i<(high?12:7);i++){
    const N=high?12:7,s=(i+.5)/N,x=(s-.5)*half*2,z=angle*(.17*(1-(s*2-1)**2)-.03);
    box(half*2/N-.006,h,.082,x,h*.49,z,'skin',.009);
    for(const y of [h*.123,h*.651])box(half*2/N,.066,.118,x,y,z+.013,'wrought',.010);
  }
}

export function vessel(k,item){
  const {box,ball,beam,rod,move,high,random}=k,p=item.profile,n=item.phase;
  move(turn(item));
  if(item.style==='wall')return wallVessel(k,item);
  if(item.style==='ladder'||p==='vat with ladder'){
    if(p==='vat with ladder')wallVessel(k,item);
    move(turn(item));
    for(const x of [-.207,.204])beam([x,0,.295],[x,1.104,-.096],.034,'timber',.031,high?9:6);
    for(let i=0;i<6;i++){
      const t=(i+.26)/6;
      beam([-.192,t*1.105,.295-.391*t],[.189,t*1.105,.295-.391*t],.025,'rimwood',.024,high?9:6);
    }
    return;
  }
  if(item.style==='bottom'){
    const r=.428,g=[[0,0],[r*.90,0],[r,.024],[r,.107],[r*.88,.128],[0,.128]];
    lathe(k,g,0,0,0,'skin');
    const fluid=n>=0x1521&&n<=0x1523?'grape':n>=0x1552&&n<=0x1554?'water':null;
    for(let t=0;t<6;t++){
      const z=(t-2.5)*.137,x=Math.sqrt(Math.max(.02,r*r-z*z));
      box(x*1.89,.034,.131,0,.137,z,fluid??'rimwood',.007);
    }
    return;
  }
  const small=p==='bucket',tub=p==='water tub',r=small?.194:tub?.396:.286,h=small?.338:tub?.424:.733;
  const role=p==='metal barrel'?'skin':'timber';
  lathe(k,[[0,0],[r*.79,0],[r*.878,.062],[r,h*.49],[r*.91,h*.83],[r*.826,h],[r*.749,h],
           [r*.809,h*.83],[r*.896,h*.50],[r*.71,h*.115],[0,.091]],0,0,0,role);
  for(const y of [.076,h*.67,h-.036])ring(k,r*(y<h*.5?.89:y<h*.74?.96:.864),.022,0,y,0,'wrought');
  if(small||tub||p==='water barrel')lathe(k,[[0,0],[r*.776,0],[r*.787,.012],[0,.012]],0,h*.738,0,'water');
  if(p==='toxic barrel')lathe(k,[[0,0],[r*.757,0],[r*.767,.011],[0,.011]],0,h*.855,0,'slime');
  if(p==='burning barrel'){
    for(let i=0;i<5;i++){const a=i*2.39,x=Math.sin(a)*r*.31,z=Math.cos(a)*r*.29;
      beam([x,h*.85,z],[x*.68,h+.064+random(i)*.16,z*.69],.058,i%3?'flame':'melt',.003,high?9:6);}
  }
  if(small){
    rod([[-r,.267,.007],[-r*.64,h+.157,.011],[0,h+.209,.020],[r*.64,h+.16,.011],[r,.267,.007]],.017,'iron');
  }
  if(high&&!small)for(let i=0;i<14;i++){
    const a=tau*i/14;
    rod([[Math.cos(a)*r*.847,.034,Math.sin(a)*r*.847],[Math.cos(a)*r*1.009,h*.49,Math.sin(a)*r*1.009],
         [Math.cos(a)*r*.854,h-.025,Math.sin(a)*r*.854]],.007,'joints');
  }
}

function fieldStone(k,item){
  const {ball,move,random,put,high}=k,p=item.profile,n=item.phase;
  const tall=p==='boulder',group=p==='rocks';
  const count=group?4:1;
  move(turn(item));
  for(let j=0;j<count;j++){
    const g=new THREE.IcosahedronGeometry(1,high?(tall?2:1):0);
    const v=g.attributes.position;
    const X=tall?(item.sliver?.34:.53):group?.182:.238;
    const H=tall?.683:.134+(n%5)*.025;
    const D=tall?(item.sliver?.28:.403):group?.159:.206;
    for(let i=0;i<v.count;i++){
      const x=v.getX(i),y=v.getY(i),z=v.getZ(i);
      const f=1+.135*Math.sin(x*7+y*9.3+z*14.2+n*3.25)+.068*Math.cos(x*14-y*31+z*6+n*.438);
      const a=clamp(x*f,-1.17,1.17);
      v.setXYZ(i,(item.sliver?Math.max(-.403,a):a)*X,Math.max(-.89,y*f)*H,Math.min(1.08,z*f)*D);
    }
    g.computeVertexNormals();
    const px=count===1?0:Math.cos(j*2.399)*.218,pz=count===1?0:Math.sin(j*2.399)*.191;
    put(g,'skin',[px,H*.89,pz]);
    if(high&&tall){
      for(let i=0;i<5;i++){
        const a=i*2.39;
        ball(px+Math.cos(a)*X*.69,H*(.72+random(i)*.63),pz+Math.sin(a)*D*.79,.089,.085,.091,
          i%2?'rimstone':'skin',true,true);
      }
    }
  }
}

export function natural(k,item){
  const {ball,beam,rod,move,high}=k,p=item.profile;
  if(p==='redwood tree')return plants(k,{...item,profile:'treeSliver',kind:p,dry:true});
  if(p==='redwood leaves')return plants(k,{...item,profile:'crownSliver',kind:p,dry:false});
  if(p!=='stuffed bear')return fieldStone(k,item);
  move(turn(item));
  ball(-.10,.109,-.03,.49,.137,.293,'skin',false);
  ball(.285,.107,.124,.195,.111,.142,'skin',false);
  ball(.421,.057,.219,.097,.062,.073,'skin',false);
  ball(.49,.058,.241,.038,.031,.032,'shadow',true,true);
  for(const x of [-.421,.18]){
    for(const z of [-.295,.263]){
      beam([x,.066,z*.59],[x+.102,.032,z*1.38],.071,'skin',.047,high?12:7);
      ball(x+.123,.028,z*1.39,.126,.034,.067,'skin',false);
    }
  }
  if(high)for(const z of [.129,.221])ball(.311,.156,z,.059,.050,.035,'furtrim',true,true);
}

export function stonework(k,item){
  const {box,beam,ball,rod,poly,move,high,random}=k,p=item.profile,n=item.phase;
  move(turn(item));
  if(p==='bust'){
    box(.272,.069,.275,0,.039,0,'skin',.015);
    box(.213,.202,.216,0,.174,0,'skin',.015);
    ball(0,.341,0,.142,.114,.109,'skin',true);
    ball(.011,.505,.011,.088,.126,.082,'skin',true);
    ball(.025,.528,.080,.033,.037,.044,'rimstone',true,true);
    return;
  }
  if(p==='wall carving'){
    const h=clamp(item.spriteHeightPx*.027,.52,1.95),w=clamp(item.widthPx*.040,.53,1.16);
    box(w,h,.136,0,h*.503,0,'skin',.012);
    for(const y of [.046,h-.041])box(w,.047,.082,0,y,.074,'rimstone',.011);
    for(const x of [-w*.46,w*.46])box(.048,h,.081,x,h*.5,.075,'rimstone',.006);
    for(let v=0;v<4;v++){
      for(let u=0;u<3;u++){
        const x=(u-1)*w*.241,y=(v+.59)*h*.236;
        const step=Array.from({length:high?11:6},(_,i)=>{
          const count=high?10:5, a=i*tau/count;
          return [x+Math.cos(a)*(w*.075),y+Math.sin(a)*(h*.089),.116];
        });
        rod(step,.015,'relief');
        if(high)ball(x,y,.129,.039,.041,.012,'rimstone',true,true);
      }
    }
    return;
  }
  if(p==='gravestone'){
    const h=clamp(item.spriteHeightPx*.031,.68,2.03),w=clamp(item.widthPx*.039,.38,.78),top=h-w*.46;
    const crown=[[w*.5,0]];
    for(let i=0;i<=12;i++){const a=i*Math.PI/12;crown.push([Math.cos(a)*w*.5,top+Math.sin(a)*w*.46]);}
    crown.push([-w*.50,0]);
    poly(crown,[],.139,'skin');
    if(!item.sliver)box(w+.100,.104,.253,0,.065,0,'rimstone',.013);
    for(const x of [-w*.441,w*.441])box(.038,top*.78,.044,x,top*.42,.087,'relief',.007);
    for(let i=0;i<(high?8:5);i++){
      const y=.18+(top-.14)*(i+.8)/(high?9:6);
      box(w*(.39+random(i+15)*.30),.012,.014,(random(i)-.5)*.036,y,.089,'relief',.003);
    }
    if(n<0x1387||n>=0x138b){
      for(let i=0;i<5;i++){
        const x=(random(i)-.5)*w*.74,y=top*(.14+random(i+5)*.82);
        ball(x,y,.089,.051,.059,.017,'lichen',true);
      }
    }
    return;
  }
  if(item.style==='base'){
    box(.67,.154,.44,0,.078,0,'skin',.022);
    box(.55,.058,.379,0,.165,0,'rimstone',.017);
    return;
  }
  if(item.style==='sliver'){
    const h=clamp(item.spriteHeightPx*.035,.27,2.34),w=clamp(item.widthPx*.031,.095,.31);
    const edge=w*.48;
    poly([[-edge,0],[edge,.098],[edge*.89,h*.43],[edge*.33,h*.62],[edge*.57,h*.81],[-edge*.48,h],[-edge*.92,h*.33]],[],.095,'skin');
    if(high)for(let j=0;j<4;j++)beam([-.02,h*j/4,.054],[.029,h*(j+.5)/4,.068],.019,'rimstone',.014,7);
    return;
  }
  return monuments(k,{...item,profile:'statue',phase:item.style==='wing'?0x1228:n});
}

export function woodwork(k,item){
  const {box,beam,ball,poly,move,rod,high,random}=k,p=item.profile,n=item.phase,direction=turn(item);
  move(direction);
  if(p==='throne')return earlierFurniture(k,{...item,profile:'throne',damaged:false});
  if(p==='table'||p==='necromancer table'){
    const w=.91,d=p==='table'?.87:1.16,hasLeg=p!=='table'||n===0x1667||n===0x166C||n===0x1669;
    const y=hasLeg?.579:.088;
    for(let i=0;i<5;i++)box(w,.069,d*.199-.006,0,y,(i-2)*d*.2,'timber',.014);
    for(let i=0;i<5;i++)for(let j=0;j<4;j++){
      if((i+j)%2===0||p.startsWith('necromancer')){
        box(w*.246,.015,d*.198,(j-1.5)*w*.25,y+.043,(i-2)*d*.2,
          p==='table'?'tableblue':(i+j)%2===0?'tableblue':'red',.003);
      }
    }
    if(hasLeg)for(const x of [-w*.431,w*.431])for(const z of [-d*.429,d*.429]){
      beam([x*.99,.017,z*1.07],[x,y-.016,z],.032,'timber',.028,high?9:5);
    }
    return;
  }
  if(p==='scaffold'){
    for(const x of [-.24,.247])for(const z of [-.257,.246]){
      beam([x,0,z],[x,1.49,z],.022,'timber',.019,high?10:6);
      if(high)ball(x,1.503,z,.032,.037,.031,'rimwood',true,true);
    }
    for(const y of [.139,.703,1.255]){
      box(.54,.046,.487,0,y,0,'timber',.009);
      beam([-.24,y-.04,.248],[.245,y+.472,.248],.023,'rimwood',.022);
    }
    return;
  }
  if(p==='post'||p==='hitching post'){
    const h=p==='post'?1.229:1.37;
    box(.116,h,.123,0,h*.50,0,'timber',.014);
    ball(0,h+.039,0,.075,.055,.071,'rimwood',true);
    if(p==='hitching post')ring(k,.071,.014,.088,h*.764,.049,'wrought','xy');
    else if(high)box(.135,.039,.145,0,h*.168,0,'rimwood');
    return;
  }
  if(p==='sign'||p==='magical sign'){
    const W=p==='sign'?.64:1.00,H=p==='sign'?.214:.241;
    box(W,H,.052,0,H*.50,0,p==='sign'?'timber':'ivory',.018);
    for(const y of [.045,H-.041])box(W*.96,.018,.034,0,y,.037,'signgold',.005);
    for(let j=0;j<5;j++){
      const x=(j-2)*W*.145;
      beam([x-.021,H*.28,.045],[x+.019,H*.63,.047],.012,p==='sign'?'signgold':'red',.010);
      if(j%2)beam([x-.031,H*.408,.049],[x+.031,H*.421,.049],.009,p==='sign'?'signgold':'red',.006);
    }
    return;
  }
  if(p==='moulding board'){
    box(.564,.049,.383,0,.024,0,'timber',.016);
    if(high)for(const z of [-.136,.132])box(.515,.012,.031,0,.055,z,'rimwood',.005);
    return;
  }
  if(p==='pillory'||p==='block'){
    const single=p==='pillory'&&[0x127E,0x127F,0x1280,0x1289,0x128A,0x128B,0x128C,0x1295].includes(n);
    const slice=p==='block'&&[0x1271,0x1273,0x1276,0x1277,0x127A,0x127C].includes(n);
    const band=single?3:slice?1:5, w=slice?.164:p==='pillory'?.78:.71;
    for(let i=0;i<band;i++){
      const z0=(i-(band-1)*.5)*.148;
      box(w,.132,.142,0,.055,z0,'skin',.015);
      if(high)for(const x of [-w*.41,w*.411])ball(x,.121,z0,.015,.010,.015,'wrought',true,true);
    }
    if(n===0x1286||n===0x1292){
      box(.121,1.318,.124,-.220,.659,.145,'timber',.015);
      beam([-.222,.782,.166],[-.190,.125,.256],.022,'wrought',.017,high?9:5);
    }
    if(n===0x1270||n===0x1278||n===0x1279)box(.325,.013,.367,.055,.123,.018,'blood',.018);
    if(n===0x1272||n===0x127B){
      beam([-.238,.049,0],[.181,.062,0],.026,'timber',.023,high?9:6);
      ball(.132,.056,.071,.084,.025,.081,'steel',true);
    }
    return;
  }
}

export function pillow(k,item){
  const {box,rod,move,high,random,ball}=k,n=item.phase;
  move(turn(item));
  const tuft=item.style==='tufted',w=tuft?.464:.43,d=tuft?.405:.348;
  box(w,.126,d,0,.071,0,'skin',.047);
  if(tuft){
    const beads=[[0,0],[-w*.332,-d*.327],[w*.332,-d*.327],[-w*.332,d*.327],[w*.332,d*.327]];
    for(const [x,z] of beads){
      ball(x,.135,z,.023,.012,.024,'thread',true,true);
      if(high)rod([[x-.066,.134,z-.05],[x,.135,z],[x+.077,.133,z+.063]],.009,'skin');
    }
  }else if(high){
    rod([[-w*.40,.136,0],[-w*.24,.145,.012],[w*.05,.136,-.025],[w*.41,.132,.018]],.006,'skin');
  }
}
