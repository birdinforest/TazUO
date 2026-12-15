import * as THREE from 'three';
import { cylinder } from './architecture.mjs';
import { lathe } from './furniture.mjs';

const face=item=>item.axes[0]==='z'?1:0;
const sin=Math.sin,cos=Math.cos;
const tau=Math.PI*2;

function torus(k,major,minor,x,y,z,role,horizontal=false){
  const mesh=new THREE.TorusGeometry(major,minor,k.high?8:5,k.high?24:12).toNonIndexed();
  if(horizontal)mesh.rotateX(Math.PI/2);
  k.put(mesh,role,[x,y,z]);
}

function barrel(k,x,z,r,h){
  const outline=[[0,0],[r*.87,0],[r,.10*h],[r*1.10,h*.50],[r,h*.91],[r*.88,h],[0,h]];
  lathe(k,outline,x,0,z,'skin');
  for(const y of [h*.115,h*.76])torus(k,r*(y<h*.5?1.00:1.037),.018,x,y,z,'hinge',true);
  if(k.high)for(let j=0;j<8;j++){
    const a=j*tau/8;
    k.beam([x+r*.91*cos(a),h*.075,z+r*.91*sin(a)],[x+r*.96*cos(a),h*.93,z+r*.96*sin(a)],.005,'joints',.006);
  }
}

function crystal(k,x,y,z,r,h,role='skin',lean=.024){
  const base=new THREE.CylinderGeometry(r*.86,r,h*.62,k.high?6:5,1).toNonIndexed();
  k.put(base,role,[x,y+h*.31,z]);
  k.beam([x,y+h*.61,z],[x+lean,y+h,z],r*.86,role,.003,k.high?6:5);
}

export function props(k,item){
  const {box,beam,ball,rod,move,high,random,put,poly}=k;
  const form=item.form,turn=item.diagonal<0?1:0;
  move(turn);
  if(form==='armorStand'){
    // A decorated display suit on a stand. The accents are independent metal and cloth.
    box(.36,.083,.33,0,.043,0,'steel',.017);
    beam([0,.08,-.051],[0,1.70,-.051],.033,'timber',.027,high?12:7);
    for(const x of [-.105,.105]){
      beam([x,.16,0],[x*.95,.61,0],.056,'skin',.066,high?12:7);
      beam([x*.96,.63,0],[x*.88,1.0,0],.071,'skin',.079,high?12:7);
      ball(x,.144,.062,.076,.064,.127,'skin');
      ball(x,.618,.031,.067,.074,.069,'trim',true,true);
    }
    ball(0,1.080,0,.213,.31,.124,'skin');
    for(const x of [-.196,.196]){
      ball(x,1.252,0,.091,.111,.095,'steel',true,true);
      beam([x,1.245,0],[x*1.31,.986,.066],.052,'skin',.043,high?10:6);
      beam([x*1.31,.986,.066],[x*1.36,.90,.156],.045,'skin',.040,high?10:6);
    }
    ball(0,1.518,0,.112,.140,.100,'steel');
    box(.18,.030,.042,0,1.504,.088,'joints',.010);
    box(.124,.082,.080,0,1.653,-.015,'redcloth',.022);
    if(high)for(const y of [.90,.96,1.02,1.08])box(.319,.037,.049,0,y,.105,'trim',.009);
    const sign=item.phase%2?1:-1;
    move(turn,sign*.26,.76,.12);
    poly([[-.153,.261],[.150,.261],[.172,.149],[.131,-.059],[0,-.231],[-.127,-.071],[-.174,.140]],[],.072,'skin');
    box(.052,.335,.039,0,.063,.059,'bronze',.006);
    return;
  }
  if(form==='log'){
    beam([-.55,.128,.011],[.55,.128,.011],.121,'skin',.105,high?14:8);
    for(const x of [-.54,.54]){
      const g=new THREE.CylinderGeometry(.105,.105,.027,high?15:8).toNonIndexed();
      g.rotateZ(Math.PI/2);put(g,'endgrain',[x,.128,.011]);
    }
    if(high)beam([-.34,.18,.070],[-.23,.290,.084],.041,'skin',.016,8);
    return;
  }
  if(form==='straw'){
    box(.56,.48,.55,0,.257,0,'skin',.028);
    for(const x of [-.207,.207]){
      beam([x,.041,-.29],[x,.49,-.29],.021,'rope',.020,high?8:5);
      beam([x,.503,-.28],[x,.503,.28],.021,'rope',.020,high?8:5);
    }
    for(let i=0;i<(high?20:6);i++){
      const x=(random(i)-.5)*.53,z=(random(i+11)-.5)*.56;
      beam([x,.495,z],[x+.043,.520,z+.044],.010,'skin',.005,high?7:5);
    }
    return;
  }
  if(form==='inertRing'){
    torus(k,.185,.025,0,.027,0,'skin',true);
    for(let i=0;i<8;i++){
      const a=i*tau/8;
      ball(cos(a)*.192,.039,sin(a)*.192,.035,.026,.035,'skin',true,true);
    }
    return;
  }
  if(form==='crystals'){
    crystal(k,0,0,0,.096,.39,'skin',.029);
    for(let i=0;i<5;i++){
      const a=i*2.399,x=cos(a)*(.108+random(i)*.041),z=sin(a)*(.115+random(5+i)*.031);
      crystal(k,x,.008,z,.057+random(i+11)*.026,.144+random(30+i)*.162,'skin',x*.44);
    }
    return;
  }
  if(form==='crystalCapsule'){
    // A stylized fantasy crystal and inert metal cradle.
    crystal(k,0,.020,0,.076,.238,'skin',.004);
    for(const y of [.035,.189])torus(k,.070,.021,0,y,0,'steel',true);
    return;
  }
  if(form==='device'){
    if(item.profile==='gear'){
      for(let i=0;i<12;i++){
        move(i/3);
        box(.063,.074,.081,.184,.045,0,'bronze',.010);
      }
      move(0);
      torus(k,.147,.045,0,.060,0,'skin',true);
      torus(k,.065,.026,0,.065,0,'trim',true);
      crystal(k,0,.02,0,.045,.134,'cyan');
      return;
    }
    if(item.profile==='power core'){
      box(.42,.139,.42,0,.072,0,'steel',.016);
      crystal(k,0,.132,0,.143,.398,'linen');
      for(const x of [-.20,.20])for(const z of [-.20,.20])beam([x,.125,z],[x*.68,.452,z*.68],.032,'bronze',.017,high?8:5);
      return;
    }
    const phase=item.phase,r=.206;
    lathe(k,[[0,.00],[.163,.00],[.230,.090],[.227,.19],[.193,.230],[0,.230]],0,0,0,'skin');
    lathe(k,[[0,.248],[.185,.248],[.191,.54],[.161,.633],[0,.633]],0,0,0,'cyan');
    for(let i=0;i<5;i++){
      const y=.218+i*.131,rad=r-.018*i;
      torus(k,rad,.031,0,y,0,i===phase%5?'cyan':'steel',true);
      for(const x of [-1,1])ball(x*rad,y,0,.030,.033,.030,'hinge',true,true);
    }
    lathe(k,[[0,.78],[.106,.78],[.126,.86],[.093,.976],[0,1.015]],0,0,0,phase===0?'cyan':'skin');
    return;
  }
  if(form==='eyes'){
    const pupil=item.phase===0?'eye':'lensDark';
    for(const x of [-.12,.12]){
      ball(x,.073,0,.065,.071,.034,'skin');
      ball(x+.012,.081,.024,.040,.052,.023,pupil);
      if(item.phase>=2)ball(x+.02,.090,.046,.012,.015,.008,'glint',true,true);
    }
    return;
  }
  if(form==='lava'){
    for(let i=0;i<11;i++){
      const a=i*2.39,r=Math.sqrt(i/11)*.32;
      ball(cos(a)*r,.071+random(i)*.206,sin(a)*r,.129,.116,.113,i%4===1?'ember':'skin',true,true);
    }
    for(let i=0;i<3;i++){
      const shift=(i-1)*.155;
      rod([[shift,.050,.21],[shift*.7,.189,.17],[shift-.045,.310,.085],[shift*.37+.03,.55+item.phase*.043,-.012]],.04,'ember');
    }
    return;
  }
  if(form==='treasure'){
    const core=20,count=high?37:core;
    for(let i=0;i<count;i++){
      const a=i*2.399,r=i<core?Math.sqrt(i/core)*.42:Math.sqrt(random(i*13))*.345,x=cos(a)*r,z=sin(a)*r*.72;
      const h=.019+random(i+5)*.115*(1-r);
      cylinder(k,.045,.013,.046,x,h,z,'skin');
      if(i%6===0)ball(x,h+.037,z,.057,.043,.043,['cyan','fruit','glint'][i%3],true,true);
    }
    box(.218,.188,.132,.11,.129,-.11,'timber');
    return;
  }
  if(form==='instrument'){
    move([0,1,3,2][item.phase]);
    box(.73,.265,.288,0,.601,-.063,'ebony',.023);
    box(.762,.088,.205,0,.467,.142,'ebony',.013);
    box(.688,.441,.072,0,.84,-.169,'ebony',.013);
    box(.655,.058,.171,0,1.085,-.151,'trim',.012);
    for(const x of [-.321,.321]){
      box(.060,.420,.060,x,.22,-.157,'ebony');
      beam([x,.020,.194],[x,.442,.148],.030,'ebony',.035);
      beam([x,.829,-.13],[x,1.053,-.025],.025,'trim',.027);
    }
    const keyboard=.528;
    for(let i=0;i<12;i++){
      const x=(i-5.5)*.048;
      box(.044,.023,.138,x,keyboard,.156,'linen',.004);
      if(i%7!==2&&i%7!==6)box(.024,.026,.086,x+.023,keyboard+.018,.135,'ebony',.003);
    }
    box(.619,.063,.047,0,.654,-.031,'timber',.011);
    for(let i=0;i<(high?12:7);i++){
      const width=high?12:7,x=(i-(width-1)/2)*(.58/width);
      beam([x,.682,-.025],[x*.96,1.060,-.105],high?.010:.013,'steel',.010);
    }
    return;
  }
  if(form==='cart'){
    const load=item.phase;
    box(.586,.085,.559,0,.238,0,'skin',.011);
    for(const x of [-.289,.289])box(.063,.232,.573,x,.373,0,'skin');
    for(const z of [-.272,.272])box(.57,.232,.061,0,.373,z,'skin');
    for(const x of [-.37,.37]){
      move(turn+1,turn?0:x,.201,turn?-x:0);
      torus(k,.176,.025,0,0,0,'timber');
      for(let j=0;j<7;j++){
        const a=j*tau/7;beam([0,0,0],[cos(a)*.165,sin(a)*.165,0],.013,'skin',.013);
      }
      ball(0,0,0,.043,.043,.047,'steel',true,true);
    }
    move(turn);
    for(const x of [-.284,.284])beam([x,.244,.239],[x*1.18,.082,.61],.031,'skin',.022);
    if(load>=2){
      for(let j=0;j<10;j++)ball((random(j)-.5)*.47,.456+random(j+11)*.041,(random(j+21)-.5)*.43,.049,.030,.051,'ale',true,true);
    }
    if(load>=4)for(const x of [-.15,.12])beam([x,.503,-.24],[x*.54,.521,.29],.015,'timber',.015);
    return;
  }
  if(form==='anchor'){
    const h=.76;
    beam([0,.075,0],[0,h,0],.045,'skin',.039,high?12:7);
    torus(k,.070,.015,0,h+.055,0,'skin');
    beam([-.172,h*.78,0],[.171,h*.78,0],.031,'skin',.030);
    rod([[-.273,.272,0],[-.198,.116,0],[0,.045,0],[.172,.112,0],[.291,.261,0]],.032,'skin');
    for(const x of [-.261,.261]){
      beam([x,.172,0],[x*1.20,.343,0],.061,'skin',.003,high?8:4);
    }
    rod([[-.059,h+.105,.010],[.068,h+.019,.058],[-.139,.508,.138],[-.048,.200,.175]],.016,'rope');
    return;
  }
  if(form==='cave'){
    const m=item.profile==='flowstone'?3:10;
    for(let i=0;i<m;i++){
      const a=i*2.399,r=Math.sqrt(i/m)*.39,height=.29+random(i+1)*.91+(i===0?.34:0),x=cos(a)*r,z=sin(a)*r*.83;
      const radius=.067+(m===3?.11:0)+random(i+6)*.068;
      const level=high?10:5,side=high?9:5;
      const rim=Array.from({length:level+1},(_,j)=>{
        const t=j/level;return new THREE.Vector2((1-t)**.68*radius*(.87+.24*random(i*31+j))+ .002,t*height);
      });
      const geo=new THREE.LatheGeometry(rim,side).toNonIndexed();
      const points=geo.attributes.position;
      for(let j=0;j<points.count;j++){
        const q=points.getY(j)/height;
        points.setX(j,points.getX(j)+q*.055*Math.cos(a));
        points.setZ(j,points.getZ(j)+q*.045*Math.sin(a));
      }
      geo.computeVertexNormals();
      put(geo,'skin',[x,.011,z]);
      if(high&&i>0)ball(x,.06,z,.077,.055,.067,'skin',true,true);
    }
    return;
  }
  if(form==='fountain'){
    const alpha=item.phase*.105;
    const core=18,count=high?40:core;
    for(let i=0;i<count;i++){
      const t=i<core?i/core:.17+(i-core)*.028,a=i*2.399,r=.025+.35*t;
      const y=Math.max(.026,Math.sin(Math.PI*t)*1.26);
      ball(sin(a+alpha)*r,y,cos(a)*r,.016,.027+.014*random(i),.017,'water',true,true);
    }
    return;
  }
  if(form==='ground'){
    const count=item.phase<2?13:8;
    for(let i=0;i<count;i++){
      const a=i*2.399,r=.42*Math.sqrt(i/count);
      ball(cos(a)*r,.019,sin(a)*r*.71,.070+.083*random(i),.015+.022*random(i+7),.088,'skin',true);
    }
    return;
  }
  if(form==='headProp'){
    ball(0,.121,0,.184,.128,.148,'skin');
    ball(0,.138,.142,.074,.064,.067,'skin');
    for(const x of [-.183,.183])ball(x,.131,.034,.080,.059,.052,'skin',true,true);
    for(const x of [-.069,.069])ball(x,.157,.146,.034,.028,.021,'eye',true,true);
    return;
  }
  if(form==='hive'){
    lathe(k,[[0,0],[.159,0],[.183,.044],[.188,.110],[.173,.194],[.12,.263],[.057,.346],[0,.372]],0,0,0);
    for(let i=0;i<6;i++)torus(k,.177-.003*i*i,.010,0,.045+i*.041,0,'skin',true);
    ball(.009,.091,.174,.055,.046,.028,'joints',true,true);
    return;
  }
  if(form==='bees'){
    const phase=item.phase,intensity=phase<8?.89:.41;
    const base=Math.round(28*intensity),count=high?Math.round(55*intensity):base;
    for(let i=0;i<count;i++){
      const a=i*2.399+phase*.081,r=i<base?Math.sqrt((i+.5)/base)*.465:Math.sqrt(random(i+8))*.235;
      const x=cos(a)*r,z=sin(a)*r*.66;
      const y=i<base?.082+random(i*12+phase)*.55:.232+random(i*12+phase)*.223;
      ball(x,y,z,.012,.014,.026,'skin',true,true);
      if(high)ball(x,y+.011,z,.025,.004,.009,'glint',true,true);
    }
    return;
  }
  if(form==='cargo'){
    for(const [x,z,r,h] of [[-.53,-.08,.164,.59],[-.32,.21,.177,.64],[-.12,-.14,.142,.50],[.39,-.13,.147,.53]]){
      barrel(k,x,z,r,h);
    }
    box(.588,.313,.431,.284,.159,.143,'cratemetal',.017);
    for(const x of [.061,.511])box(.042,.340,.461,x,.163,.143,'steel');
    for(let i=0;i<6;i++)box(.079,.047,.406,.047+.094*i,.339,.143,'steel',.005);
    return;
  }
  throw new Error(`Missing object form ${form}`);
}
