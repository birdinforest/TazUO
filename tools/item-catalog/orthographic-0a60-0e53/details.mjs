import * as THREE from 'three';
import { household, lathe, torch } from '../orthographic-0652-0a5f/furniture.mjs';
import { props as previousProps } from '../orthographic-0652-0a5f/props.mjs';

const tau=2*Math.PI;
const face=item=>item.axes[0]==='z'?1:0;

function ring(k,r,thin,x,y,z,role='skin',horizontal=true){
  const g=new THREE.TorusGeometry(r,thin,k.high?9:6,k.high?27:13).toNonIndexed();
  if(horizontal)g.rotateX(Math.PI/2);
  k.put(g,role,[x,y,z]);
}

function sheet(k,w,d,h,role,x=0,z=0){
  k.box(w,h,d,x,h/2,z,role,.012);
}

export function sceneProp(k,item){
  const {box,beam,ball,move,rod,high,random}=k;
  const name=item.profile,n=item.phase;
  move(face(item));
  if(name==='cargo')return previousProps(k,{...item,form:'cargo'});
  if(name==='metal chest'||name==='wooden chest')return closedChest(k,item);
  if(name==='goblet'||name==='bottle')return household(k,item);
  if(name==='cauldron'){
    const w=.27,h=.29;
    lathe(k,[[0,0],[.131,0],[.191,.023],[w,.097],[w*.97,.183],[w*.73,.230],[w*.69,.260],
      [w*.81,.265],[w*.80,h],[w*.68,h],[w*.64,.261],[w*.62,.228],[w*.77,.143],[0,.065]],0,.049,0,'skin');
    for(const x of [-.180,.180]){
      ring(k,.060,.018,x,.218,.013,'steel',false);
      beam([x,.018,.082],[x*.85,.119,.058],.032,'skin',.025,high?8:5);
    }
    for(let j=0;j<7;j++){
      const a=j*tau/7;ball(w*.79*Math.cos(a),.033,w*.79*Math.sin(a),.033,.032,.033,j%2?'charcoal':'ember',true,true);
    }
    return;
  }
  if(name==='candelabra')return torch(k,{...item,form:'lighting',profile:'candelabra'});
  if(name==='lamp post'){
    const tall=2.26,b=.16;
    lathe(k,[[0,0],[b,0],[b,.057],[.115,.096],[.088,.20],[.046,.31],[.045,tall-.31],[.061,tall-.27],[.059,tall-.22]],
      0,0,0,'skin');
    for(const x of [-.081,.081])for(const z of [-.081,.081])beam([x,tall-.22,z],[x,tall+.047,z],.014,'skin',.012,high?9:5);
    box(.179,.256,.173,0,tall-.089,0,n%2===0?'lamplight':'frosted',.018);
    const cap=new THREE.ConeGeometry(.163,.169,4,1).toNonIndexed();
    cap.rotateY(Math.PI*.25);
    k.put(cap,'skin',[0,tall+.132,0]);
    ball(0,tall+.225,0,.031,.053,.031,'steel',true,true);
    return;
  }
  if(/vase/.test(name)){
    const l=name.startsWith('large')?.40:.26,r=n<=0xB46?l*.43:l*.49;
    lathe(k,[[0,0],[r*.50,0],[r*.64,l*.12],[r*.88,l*.25],[r,l*.47],[r*.90,l*.65],
      [r*.62,l*.78],[r*.38,l*.84],[r*.43,l*.99],[r*.39,l],[r*.31,l],[r*.27,l*.83],[0,l*.16]],0,0,0);
    if(n===0xB45)for(const x of [-r*.52,r*.52]){
      rod([[x,l*.82,0],[x*1.88,l*.88,0],[x*2.04,l*.64,0],[x*1.44,l*.63,0]],.014,'skin');
    }
    return;
  }
  if(name==='book'||name==='damaged books'){
    const amount=name==='book'?1:4;
    for(let i=0;i<amount;i++){
      move(face(item)+i*.29,(random(i)-.5)*.15,i*.047,(random(i+15)-.5)*.17);
      box(.250,.054,.349,0,.037,0,'paper',.006);
      for(const y of [.011,.069])box(.275,.020,.367,0,y,0,i%2?'leather':'bookred',.008);
      box(.035,.075,.370,-.123,.037,0,i%2?'leather':'bookred',.009);
      for(const z of [-.096,.103])box(.234,.011,.015,-.012,.083,z,'brass',.004);
      if(high)for(const x of [-.05,.039])beam([x,.087,-.072],[x,.087,.073],.006,'brass',.005);
    }
    return;
  }
  if(name==='peg board'){
    box(.83,.229,.061,0,.211,0,'skin',.015);
    for(const x of [-.30,-.109,.091,.29]){
      beam([x,.235,.020],[x,.166,.135],.018,'skin',.015,high?10:6);
      ball(x,.164,.138,.024,.023,.024,'trim',true,true);
    }
    return;
  }
  if(name==='logs'){
    for(let i=0;i<3;i++)for(let j=0;j<3-i;j++){
      const x=(j-(2-i)*.5)*.142,y=.068+i*.104,r=.070;
      beam([x,y,-.245],[x+.021,y+.008,.241-.025*j],r,'timber',r*.83,high?12:7);
      ball(x+.021,y+.009,.236-.025*j,.059,.055,.015,'endgrain',false);
    }
    return;
  }
  if(name==='debris'){
    for(let i=0;i<(high?9:6);i++){
      const a=i*2.399,length=.26+random(i)*.34,x=Math.cos(a)*.18,z=Math.sin(a)*.14;
      beam([x-Math.cos(a)*length,.029+random(i+5)*.054,z-Math.sin(a)*length],
        [x+Math.cos(a)*length,.022+random(i+9)*.056,z+Math.sin(a)*length],name==='logs'?.052:.043,'skin',.030,high?8:5);
    }
    return;
  }
  const count=name==='sand'?6:7;
  for(let i=0;i<count;i++){
    const a=i*2.399,d=.24*Math.sqrt(i/count);
    ball(Math.cos(a)*d,.035+random(i)*.062,Math.sin(a)*d,.087+.021*random(i+6),.034+.034*random(i+9),.083,'skin',true);
  }
}

export function artwork(k,item){
  const {box,beam,ball,move,high,random,patch}=k;
  move(face(item));
  const poster=item.profile==='wanted poster',ruined=item.profile==='ruined painting';
  const w=poster?.62:.74,h=poster?.79:.94;
  box(w,h,.042,0,h*.50,0,poster?'paper':'picture',.012);
  if(poster){
    box(w*.67,h*.53,.008,0,h*.63,.023,'ink',.003);
    box(.251,.276,.012,0,h*.64,.032,'paper',.002);
    ball(-.032,h*.678,.042,.091,.101,.016,'ink',false);
    for(let j=0;j<(high?5:3);j++){
      box(w*(.41+random(j)*.22),.009,.009,-.031,h*(.37-j*.036),.032,'ink',.002);
    }
  }else{
    for(const x of [-w*.504,w*.504])box(.058,h+.050,.086,x,h*.49,0,'timber',.007);
    for(const y of [0,h])box(w+.066,.051,.082,0,y,0,'timber',.007);
    for(const x of [-w*.46,w*.46])box(.015,h-.047,.019,x,h*.49,.042,'brass',.003);
    if(ruined){
      const rip=[[[-.190,h*.140,.027],[-.064,h*.108,.025],[.15,h*.575,.027],[.081,h*.677,.024]]];
      patch(rip,'ink');
    }
  }
}

function closedChest(k,item){
  const {box,beam,rod,ball,move,poly,high}=k;
  const metal=item.profile==='metal chest',w=.81,d=.52,h=.284;
  const turn=face(item);
  move(turn);
  box(w,h,d,0,h*.50,0,metal?'hinge':'timber',.024);
  const arc=[[-d/2,0],[d/2,0]];
  for(let i=0;i<=10;i++){
    const t=i/10*Math.PI;
    arc.push([d*.50*Math.cos(t),Math.sin(t)*.179]);
  }
  move(turn+1,0,h,0);poly(arc,[],w,metal?'hinge':'timber');
  move(turn);
  for(const x of [-.306,.306]){
    rod([[x,.053,d*.52],[x,h,d*.52],[x,h+.139,d*.36],[x,h+.182,0],
      [x,h+.139,-d*.36],[x,h,-d*.52],[x,.063,-d*.52]],.037,'brass');
    if(high)for(const y of [.083,.192,.273])ball(x,y,d*.56,.017,.017,.011,'steel',true,true);
  }
  box(.116,.123,.033,0,.263,d*.54,'brass',.009);
  box(.022,.037,.019,0,.260,d*.602,'ink',.005);
  if(high)for(const x of [-w*.48,w*.48])beam([x,.078,-d*.46],[x,.078,d*.46],.016,'brass');
}

export function smallObjects(k,item){
  const {box,beam,ball,move,rod,poly,high,random,put}=k;
  const p=item.profile,turn=face(item),n=item.phase;
  move(turn);
  if(/metal chest|wooden chest/.test(p))return closedChest(k,item);
  if(p==='crate'){
    const size=item.widthPx>=36?.87:.62,h=size*.77;
    box(size,h,size,0,h*.5,0,'timber',.015);
    for(const y of [.057,h-.062]){
      for(const z of [-size*.49,size*.49])box(size+.025,.081,.045,0,y,z,'trim',.011);
      for(const x of [-size*.49,size*.49])box(.046,.079,size+.016,x,y,0,'trim',.011);
    }
    const d=size*.373;
    beam([-d,.089,size*.515],[d,h-.107,size*.515],.036,'trim',.034);
    if(high)for(let j=0;j<4;j++)box(.011,h*.68,.012,(j-1.5)*size*.174,h*.505,size*.502,'joints',.002);
    return;
  }
  if(p==='barrel of bones'){
    lathe(k,[[0,0],[.184,0],[.226,.09],[.244,.33],[.212,.562],[.188,.587],[.176,.561],[.189,.22],[0,.05]],0,0,0,'timber');
    for(const y of [.123,.402])ring(k,.222,.019,0,y,0,'steel');
    for(let i=0;i<(high?11:7);i++){
      const a=i*2.399,r=.145*Math.sqrt(i/11),x=Math.cos(a)*r,z=Math.sin(a)*r;
      beam([x,.492,z],[x+.041,.600+random(i)*.094,z-.058],.018,'linen',.014,high?8:6);
      ball(x+.041,.604+random(i)*.096,z-.058,.025,.025,.024,'linen',true);
    }
    return;
  }
  if(p==='stone'||p==='sword in a stone'){
    for(let i=0;i<5;i++){
      const a=i*2.399,r=Math.sqrt(i/5)*.255;
      ball(Math.cos(a)*r,.075+random(i)*.069,Math.sin(a)*r,.133+random(i)*.076,.139,.173,'skin',true);
    }
    if(p!=='stone'){
      beam([0,.173,0],[0,.82,.011],.038,'steel',.034);
      beam([-.130,.748,0],[.130,.748,0],.021,'brass',.019);
      beam([0,.751,0],[0,.925,0],.028,'leather',.027,high?9:6);
      ball(0,.931,0,.046,.047,.037,'brass',true);
    }
    return;
  }
  if(p==='brazier'){
    lathe(k,[[0,0],[.175,0],[.204,.042],[.213,.080],[.177,.111],[.126,.265],[.232,.357],[.261,.431],
      [.238,.459],[.213,.404],[.159,.355],[0,.35]],0,.122,0,'skin');
    for(let i=0;i<3;i++){
      const a=i*tau/3,x=Math.cos(a),z=Math.sin(a);
      rod([[x*.194,.020,z*.194],[x*.106,.160,z*.106],[x*.180,.311,z*.18],[x*.196,.449,z*.194]],.019,'skin');
    }
    for(let i=0;i<(high?17:10);i++){
      const a=i*2.399,r=Math.sqrt(i/17)*.188;
      ball(Math.cos(a)*r,.502+random(i)*.044,Math.sin(a)*r,.041,.035,.041,i%3===0?'charcoal':'ember',true,true);
    }
    return;
  }
  if(['campfire','kindling','embers','burned wood'].includes(p)){
    const flame=p==='campfire',char=p==='embers'||p==='burned wood';
    const amount=p==='embers'?7:5;
    for(let i=0;i<amount;i++){
      const a=i*2.399,c=Math.cos(a),s=Math.sin(a),l=.17+random(i)*.13;
      beam([-.91*c*l,.018,-.91*s*l],[c*l,.090,s*l],p==='kindling'?.021:.038,char?'charcoal':'timber',.019,high?8:5);
    }
    if(char||flame){
      for(let i=0;i<(high?9:5);i++){
        const a=i*2.399,d=.16*Math.sqrt(i/9);
        ball(Math.cos(a)*d,.059+random(i)*.034,Math.sin(a)*d,.041,.031,.046,'ember',true,true);
      }
    }
    if(flame){
      const h=.23+(n-0xDE3)*.035;
      for(let i=0;i<4;i++){
        const a=i*2.399,x=Math.cos(a)*.057,z=Math.sin(a)*.064,y=h*(.34+.093*i);
        beam([x,.116,z],[x*.27+.035,y+.155,z*.18],.045,'flame',.003,high?9:6);
      }
    }
    return;
  }
  if(p==='red moongate'){
    const g=new THREE.SphereGeometry(1,high?29:15,high?22:12).toNonIndexed();
    g.scale(.474,1.035,.191);
    put(g,'portal',[0,1.06,0]);
    const s=new THREE.SphereGeometry(1,high?20:12,high?14:8).toNonIndexed();
    s.scale(.272,.727,.130);
    put(s,'portalcore',[0,1.059,0]);
    return;
  }
  if(p==='crystal ball'){
    lathe(k,[[0,0],[.124,0],[.132,.028],[.109,.061],[.083,.092],[.056,.132],[.101,.163],[0,.164]],0,0,0,'brass');
    ball(0,.260,0,.133,.133,.133,'orb',false);
    if(high)ball(-.043,.307,.047,.023,.016,.016,'glint',true,true);
    return;
  }
  if(/jars|empty vial|bloody water/.test(p)){
    if(p==='bloody water'){
      lathe(k,[[0,0],[.130,0],[.159,.044],[.179,.159],[.166,.178],[.142,.174],[.104,.032],[0,.03]],0,0,0,'skin');
      lathe(k,[[0,.118],[.15,.118],[.15,.129],[0,.129]],0,0,0,'red');return;
    }
    const amount=p==='empty vial'?1:2+n%3;
    for(let i=0;i<amount;i++){
      const x=(i%2-.5)*.185,z=Math.floor(i/2)*.174-.051,h=p==='empty vial'?.29:.211,r=p==='empty vial'?.041:.078;
      lathe(k,[[0,0],[r*.82,0],[r,.05],[r,h*.71],[r*.86,h*.84],[r*.68,h*.89],[r*.91,h],
        [r*.76,h],[r*.64,h*.93],[r*.53,h*.26],[0,h*.25]],x,0,z);
      if(p!=='empty jars'&&p!=='empty vial'){
        lathe(k,[[0,h-.015],[r*.83,h-.015],[r*.92,h+.023],[r*.83,h+.043],[0,h+.042]],x,0,z,'red');
      }
    }
    return;
  }
  if(p==='fishing net'){
    const w=.83,d=.89,grid=high?10:6;
    move(turn+.5);
    for(let axis=0;axis<2;axis++){
      move(turn+.5+axis);
      for(let i=0;i<=grid;i++){
        const x=(i/grid-.50)*w;
        rod([[x,.018,-d*.49],[x+.025,.054+.020*random(i),-.090],[x-.014,.035,d*.49]],.006,'skin');
      }
    }
    if(high)for(let i=0;i<12;i++){
      const a=i*tau/12;ball(Math.cos(a)*w*.44,.021,Math.sin(a)*d*.43,.015,.017,.016,'brass',true,true);
    }
    return;
  }
  if(p==='fishing weight'){
    ring(k,.058,.014,0,.029,0,'brass',true);
    ball(.057,.038,.010,.053,.035,.046,'skin',true);return;
  }
  if(p==='small fish'){
    const many=n>=0xDD7,count=many?4+n%3:1;
    for(let i=0;i<count;i++){
      move(turn+i*.31,many?(random(i)-.5)*.59:0,.016,many?(random(i+4)-.5)*.47:0);
      ball(-.021,.040,0,.144,.035,.067,'skin',false);
      const g=new THREE.BufferGeometry();
      g.setAttribute('position',new THREE.Float32BufferAttribute([.08,.031,0,.202,.027,.060,.177,.030,0,.08,.031,0,.177,.03,0,.202,.029,-.061],3));
      g.setAttribute('uv',new THREE.Float32BufferAttribute([0,.5,1,1,.65,.5,0,.5,.65,.5,1,0],2));g.computeVertexNormals();
      put(g,'fin');
      ball(-.129,.044,.025,.012,.013,.010,'ink',true,true);
    }
    return;
  }
  if(/scroll|bandage/.test(p)){
    const band=p.includes('bandage'),amount=band&&p!=='clean bandage'?2:1;
    for(let j=0;j<amount;j++){
      move(turn+j*.32,0,.009,j*.107);
      box(.294,.026,band?.105:.173,0,.031,0,band?'linen':'skin',.010);
      if(band){
        rod([[-.132,.046,-.03],[-.054,.071,.010],[.047,.035,-.014],[.141,.063,.012]],.018,p.includes('bloody')?'red':'linen');
      }else{
        for(const x of [-.127,.127])beam([x,.039,-.099],[x,.039,.099],.031,'skin',.026,high?12:7);
        if(p!=='blank scroll'){
          beam([-.031,.087,-.094],[.030,.077,.083],.014,['red','leaf','blue','violet','brass'][n%5],.014,high?8:5);
          ring(k,.038,.012,0,.076,.010,'brass',true);
        }
      }
    }
    return;
  }
  if(/backgammon|chessmen|checkers|cards/.test(p)){
    const dark=n%2===0;
    if(p==='backgammon board'){
      for(const x of [-.162,.162]){
        box(.317,.051,.490,x,.028,0,'timber',.007);
        box(.275,.011,.459,x,.057,0,'sail',.004);
        for(let j=0;j<6;j++){
          const z=(j-2.5)*.061;
          beam([x-.107,.066,z],[x+.095,.066,z],.010,j%2?'red':'paper',.001);
        }
      }
      for(const z of [-.19,.194])box(.054,.019,.062,0,.052,z,'brass',.002);return;
    }
    const count=p==='cards'?1+n%3:p==='chessmen'?4:6;
    for(let i=0;i<count;i++){
      const x=(i%3-1)*.115,z=Math.floor(i/3)*.121;
      if(p==='chessmen'){
        const h=.077+.023*(i%3);
        lathe(k,[[0,0],[.041,0],[.042,.022],[.023,.029],[.014,.051],[.021,h-.025],[.013,h],[0,h]],x,0,z,dark?'skin':'linen');
      }else if(p==='checkers'){
        lathe(k,[[0,0],[.035,0],[.038,.016],[.035,.023],[0,.023]],x,0,z,dark?'red':'linen');
      }else{
        box(.101,.010,.149,x,.018+i*.009,z,'skin',.004);
        ball(x,.024+i*.009,z,.022,.004,.024,dark?'ink':'red',true,true);
      }
    }
    return;
  }
  if(p==='scissors'||p==='knitting'){
    if(p==='scissors'){
      for(const s of [-1,1]){
        ring(k,.043,.012,s*.048,.024,-.081,'skin',true);
        beam([s*.036,.022,-.038],[-s*.062,.027,.132],.014,'skin',.004,high?8:5);
      }
      ball(0,.040,.011,.016,.009,.014,'steel',true,true);
    }else{
      box(.219,.036,.191,0,.037,0,'skin');
      for(const s of [-1,1])beam([s*.143,.072,.168],[-s*.127,.070,-.054],.009,'timber',.003,high?8:5);
      ball(.131,.056,-.081,.055,.054,.055,'skin');
    }
    return;
  }
  if(/wig|hair|feathers|wool|cotton|yarn/.test(p)){
    if(p==='wig stand'){
      lathe(k,[[0,0],[.099,0],[.114,.022],[.092,.047],[.024,.071],[.023,.181],[.071,.198],
        [.075,.272],[.057,.337],[0,.371]],0,0,0);return;
    }
    if(p==='wig'){
      const waves=high?16:9;
      ball(0,.138,0,.115,.161,.133,'skin');
      for(let i=0;i<waves;i++){
        const a=i*tau/waves,r=.107;
        rod([[Math.cos(a)*r*.33,.269,Math.sin(a)*r*.3],[Math.cos(a)*r,.144,Math.sin(a)*r],
          [Math.cos(a)*r*.91,.016+random(i)*.029,Math.sin(a)*r*.91]],.016,'skin');
      }
      return;
    }
    if(p==='feathers'){
      for(let i=0;i<3;i++){
        const x=(i-1)*.045;
        beam([x,.009,-.052],[x*.86,.083,.157],.010,'skin',.002,high?8:5);
        ball(x,.062,.086,.021,.014,.074,'skin',false);
      }
      return;
    }
    if(p==='ball of yarn'){
      ball(0,.097,0,.103,.104,.095,'skin');
      const points=[];
      for(let j=0;j<=24;j++){
        const a=j/24*tau*1.5;
        points.push([a*.024,.022+Math.sin(a)*.010,Math.cos(a)*.046]);
      }
      rod(points,.009,'skin');return;
    }
    if(p==='bale of cotton'){
      box(.47,.227,.40,0,.114,0,'skin',.056);
      for(const x of [-.127,.127])ring(k,.185,.014,x,.115,0,'rope',false);
    }else{
      for(let i=0;i<(high?17:10);i++){
        const a=i*2.399,r=Math.sqrt(i/17)*.162;
        ball(Math.cos(a)*r,.034+random(i)*.076,Math.sin(a)*r,.053,.042,.062,'skin',true);
      }
    }
    return;
  }
  throw Error(`Unmapped small prop ${p} ${n.toString(16)}`);
}
