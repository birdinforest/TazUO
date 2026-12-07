import * as THREE from 'three';
import { floor } from '../orthographic-042c-0651/model.mjs';

const mix=THREE.MathUtils.lerp;
const orient=item=>item.axes[0]==='z'?1:0;
const cylinder=(k,w,h,d,x,y,z,role='skin')=>{
  const geo=new THREE.CylinderGeometry(1,1,h,k.high?14:8).toNonIndexed();
  geo.scale(w,1,d);
  k.put(geo,role,[x,y,z]);
};

export function door(k,item){
  const {box,beam,ball,move,rod,high}=k;
  const h=2.52,w=1.13,t=item.style==='forged'?.109:.102;
  const hand=item.hinge;
  move(orient(item));
  const side=w/2-.062;
  if(item.aperture){
    for(let i=0;i<7;i++){
      const x=(i-3)*.161;
      box(.034,h-.026,.056,x,h/2,0,'skin',.004);
      if(item.style==='dropGrille')beam([x,.065,0],[x,-.095,0],.022,'skin',.002,high?7:4);
    }
    const rows=item.style==='dropGrille'?[.40,1.1,1.72,2.39]:[.17,.44,.72,1,1.28,1.56,1.84,2.12,2.37];
    for(const y of rows)box(w,.035,.061,0,y,0,'skin',.003);
  }else if(item.style==='wicker'){
    box(w-.114,h-.235,.038,0,h/2,0,'skin');
    if(high)for(let i=0;i<21;i++){
      const y=.15+i*(h-.29)/20;
      beam([-side,y,.019],[side,y,.019],.012,'skin',.012,6);
    }
    for(const x of [-.27,0,.27])box(.023,h-.18,.045,x,h/2,.012,'trim');
  }else if(item.style==='forged'){
    box(w-.10,h-.10,t-.031,0,h/2,0,'skin');
    for(const y of [.49,1.26,2.03]){
      box(w-.19,.55,.040,0,y,.058,'steel',.014);
      box(w-.26,.46,.036,0,y,.078,'skin',.010);
      if(high)for(const x of [-.343,.343])for(const dy of [-.219,.219])ball(x,y+dy,.108,.022,.022,.012,'steel');
    }
    const g=new THREE.TorusGeometry(.070,.013,high?8:5,high?18:10).toNonIndexed();
    k.put(g,'steel',[-hand*.32,1.11,.111]);
  }else{
    const columns=item.style==='planked'?5:6;
    for(let i=0;i<columns;i++){
      const width=(w-.12)/columns;
      box(width-.009,h-.108,t-.031,-(w-.12)/2+(i+.5)*width,h/2,0,'skin',.007);
    }
    if(['braced','braceLight'].includes(item.style)){
      for(const face of [-1,1])beam([-side*hand,.345,face*.068],[side*hand,h-.350,face*.068],.064,'skin',.037);
    }
    for(const y of [.254,h*.51,h-.25]){
      if(item.style==='braceLight'&&y===h*.51)continue;
      box(w-.18,.115,.054,0,y,.069,item.style==='blueBound'?'steel':'skin');
      if(high)for(const x of [-.36,-.12,.12,.36])ball(x,y,.102,.022,.022,.012,'steel');
    }
    for(const y of [.355,h-.41]){
      box(.337,.074,.038,hand*(w/2-.183),y,.093,'hinge');
      beam([hand*side,y-.08,.089],[hand*side,y+.08,.089],.031,'hinge',.031,high?10:6);
    }
    box(.089,.138,.031,-hand*.376,1.08,.075,'hinge');
    rod([[-hand*.36,1.125,.099],[-hand*.31,1.063,.130],[-hand*.39,1.032,.101]],.013,'steel');
  }
  for(const x of [-side,side])box(.101,h,t+.023,x,h/2,0,'skin',.015);
  for(const y of [.075,h-.070])box(w,.133,t+.018,0,y,0,'skin',.020);
}

export function steps(k,item,half){
  const {box,ball,high,random,move,put,beam}=k;
  const type=item.profile,H=type==='landing'?.20:type.startsWith('rock')?Math.max(.92,item.height):.635;
  let turn=item.turn??0;
  if(type==='run'||type==='ramp'){
    // Same direction across the object plane as the visible tread seams.
    turn=item.treadAxis==='z'?1:0;
    if((item.turn??0)>=2)turn+=2;
  }
  move(turn);
  const W=2*half;
  const shape=(contour,y,height,role='skin')=>{
    const sh=new THREE.Shape(contour.map(([x,z])=>new THREE.Vector2(x,-z)));
    const g=new THREE.ExtrudeGeometry(sh,{depth:height,bevelEnabled:false});
    const uv=g.attributes.uv;
    for(let j=0;j<uv.count;j++)uv.setXY(j,THREE.MathUtils.clamp(uv.getX(j)/W+.5,0,1),
      THREE.MathUtils.clamp(uv.getY(j)/W+.5,0,1));
    g.rotateX(-Math.PI/2);
    g.translate(0,y,0);
    put(g,role);
  };
  const rect=(a,b,c,d)=>[[a,c],[b,c],[b,d],[a,d]];
  const stone=!['oak','paleoak','redcloth'].includes(item.skin);
  const block=(left,right,back,front,bottom,height,index)=>{
    const w=right-left,d=front-back,y=bottom+height/2;
    box(w,height,d,(left+right)/2,y,(back+front)/2,'skin',stone?.026:.012);
    if(high&&w>.25&&d>.04&&type!=='rockSide'){
      const cuts=stone?Math.max(2,Math.round(w/.27)):Math.max(2,Math.round(d/.115));
      for(let j=0;j<cuts;j++){
        const dx=stone?w/cuts:w;
        const dz=stone?d:d/cuts;
        const x=stone?left+(j+.5)*dx:(left+right)/2;
        const z=stone?(back+front)/2:back+(j+.5)*dz;
        const raise=.009+(stone?random(index*7+j)*.009:.005);
        box(dx-.014,raise,dz-.010,x,bottom+height+raise/2,z,stone?'tread':'skin',.006);
      }
    }
  };
  if(type==='block'||type==='landing'){
    if(item.sloped){
      const d=W/11;
      for(let i=0;i<11;i++)block(-half,half,-half+i*d,-half+(i+1)*d,0,H*(i+1)/11,i);
    }else block(-half,half,-half,half,0,H,0);
    return;
  }
  if(type==='run'||type==='ramp'||type==='rockRun'||type==='rockSide'){
    const n=type==='ramp'?10:type.startsWith('rock')?5:3,d=W/n;
    for(let i=0;i<n;i++){
      const height=H*(i+1)/n,z=-half+i*d;
      if(type.startsWith('rock')){
        const width=type==='rockSide'?W*.37:W*.70;
        block(-half,-half+width,z,z+d,0,height,i);
        for(let j=0;j<(high?7:4);j++){
          const s=.061+.041*random(i*5+j), xx=-half+width*(.05+.89*random(j*2));
          ball(xx,height-.016,z+.09+d*.41*random(j*5+1),s,.036+s*.32,s,'skin',true,true);
        }
        for(let row=0;row<=i;row++){
          const y=(row+.51)*H/n;
          box(width*.91,H/n*.88,.073,-half+width*.47,y,z+.013,'skin',.025);
        }
      }else block(-half,half,z,z+d+.001,0,height,i);
    }
    return;
  }
  const arc=(r,start,end,cx=0,cz=0)=>{
    const contour=[];
    for(let j=0;j<=(high?12:6);j++){
      const angle=mix(start,end,j/(high?12:6));
      contour.push([cx+r*Math.cos(angle),cz+r*Math.sin(angle)]);
    }
    return contour;
  };
  if(type==='round'||type==='arc'||type==='fan'||type==='well'){
    for(let i=0;i<3;i++){
      const r=type==='round'?half*(1-.290*i):W*(1-.29*i);
      const outline=type==='round'?arc(r,0,2*Math.PI):
        type==='well'?rect(-half,half,-half,half):[[-half,-half],...arc(r,0,Math.PI/2,-half,-half)];
      if(type==='well'){
        // Open an inward quarter at each course with successively wider margins.
        const rad=W*(.82-.23*i);
        shape([[half,-half],[half,half],[-half,half],...arc(rad,Math.PI*.5,0,-half,-half)],H*i/3,H/3);
      }else shape(outline,H*i/3,H/3);
    }
    return;
  }
  for(let i=0;i<3;i++){
    const {a,b,size}={a:-half+i*W*.24,b:half-i*W*.24,size:i*W*.27};
    const low=H*i/3, course=H/3;
    if(type==='pyramid'||type==='cap')block(a,b,a,b,low,course,i);
    else if(type==='inside'||type==='return'){
      const r=-half+size;
      block(r,half,-half,r+.012,low,course,i);
      block(-half,half,r+.012,half,low,course,i+3);
    }else if(type==='wing'||type==='turn'){
      block(-half,half,-half,half-size,low,course,i);
      if(i)block(-half,-half+W*.50,half-size,half,low,course,i+3);
    }
  }
}

export function decking(k,item,half){
  if(item.profile==='rect'){
    floor(k,{...item,layout:'planks',joints:[null,item.phase%2?.46:null,null]},half);
    return;
  }
  const turn=item.trim??0;
  k.move(turn);
  const n=6,w=2*half/n;
  for(let i=0;i<n;i++){
    const x=-half+(i+.5)*w;
    const z=Math.min(half,Math.sqrt(Math.max(.12,(half*1.27)**2-x*x)));
    k.box(w-.010,.132,z+half,x,-.067,(z-half)/2,'skin',.009);
  }
}

export function fence(k,item,half){
  const {box,beam,ball,move,high}=k;
  const gate=item.form==='gate',iron=item.style==='iron',banister=item.style==='banister';
  const h=banister?.91:item.style==='edging'?.13:Math.max(.70,item.height);
  const width=gate?1.11:1.16,c=width/2;
  const arms=item.profile==='corner'?[0,1]:[0];
  const post=(x,b,t)=>{
    const size=iron?.048:.102;
    box(size,t-b,size,x,(t+b)/2,0,'skin',.012);
    if(iron)beam([x,t,0],[x,t+.121,0],.035,'steel',.001,high?6:4);
    else if(item.style!=='edging')ball(x,t+.020,0,.056,.045,.056,'skin',true,true);
  };
  for(const arm of arms){
    move((orient(item)+arm)%4,item.profile==='corner'&&arm?.46:0,0,item.profile==='corner'&&!arm?.46:0);
    if(item.profile==='post'){post(0,0,h);continue;}
    const slope=item.slope?(item.diagonal<0?-1:1)*.47:0;
    const tilt=x=>x*slope;
    const start=-c+.024,end=c-.025;
    const rows=item.style==='edging'?[.076]:banister?[h*.90]:[h*.18,h*.52,h*.85].filter((_,i)=>iron||gate||i!==1);
    for(const y of rows)beam([start,y+tilt(start),0],[end,y+tilt(end),0],iron?.025:.043,'skin',iron?.019:.038);
    if(item.style==='edging'){if(high)for(const x of [-.37,-.08,.23])ball(x,.081+tilt(x),.036,.022,.018,.021,'bronze');continue;}
    const count=iron?5:item.style==='split'?2:banister?4:gate?5:4;
    for(let j=0;j<count;j++){
      const x=mix(start,end,j/(count-1));
      if(!iron&&!banister&&item.style!=='split'&&j>0&&j<count-1){
        box(width*.145,h*.92,.053,x,h*.49+tilt(x),-.012,'skin',.008);
      }else post(x,Math.min(0,tilt(x)),h+tilt(x));
    }
    if(gate){
      const hand=item.hinge;
      box(.092,.103,.056,-hand*.383,h*.53,.060,'hinge');
      for(const y of [h*.22,h*.79]){
        box(.210,.057,.062,hand*.433,y,.054,'hinge');
        beam([hand*.52,y-.07,.076],[hand*.52,y+.07,.076],.026,'steel',.026,high?9:6);
      }
      if(iron){
        for(const side of [-1,1]){
          const c=side*.203;
          k.rod([[c,h*.49,.035],[c+side*.076,h*.58,.036],[c+side*.104,h*.68,.036],[c+side*.046,h*.728,.036],
            [c-side*.002,h*.671,.036],[c+side*.050,h*.636,.036]],.018,'skin');
        }
      }else beam([-c+.08,h*.12,.042],[c-.08,h*.82,.042],.033,'skin',.028);
    }else if(high){
      for(const x of [-.40,-.11,.19,.46])ball(x,h*.85+tilt(x),.030,.017,.018,.012,'hinge');
    }
  }
}

export function rail(k,item){
  const {box,beam,move,high}=k;
  const h=item.profile==='column'?Math.max(1,item.height):Math.max(.48,item.height);
  const w=item.profile==='column'?.40:.32;
  move(orient(item));
  if(item.profile!=='railsOnly'){
    const rows=item.profile==='column'?8:3;
    for(let i=0;i<rows;i++){
      const y=(i+.5)*h/rows,wall=w*(1-i/rows*.21);
      box(wall,h/rows-.008,wall,0,y,0,'skin',.025);
    }
    box(w+.061,.083,w+.061,0,.044,0,'skin');
    beam([0,h,0],[0,h+.16,0],w*.53,'tread',.055,high?8:4);
  }
  if(['onePost','railsOnly'].includes(item.profile)){
    for(const y of [h*.31,h*.72]){
      beam([item.profile==='railsOnly'?-.56:0,y,0],[.56,y,0],.046,'timber',.033);
      if(high)for(const x of [.12,.43])k.ball(x,y,.040,.018,.020,.013,'hinge');
    }
  }
}

export function suspension(k,item){
  const {beam,rod,box,ball,move,high}=k;
  move(orient(item));
  const length=1.15,h=2.55,sway=(item.phase-11.5)*.006;
  if(item.pole){
    beam([-.52,0,0],[-.52,h,0],.048,'timber',.039,high?12:7);
    for(const y of [.24,1.29,h-.098])box(.118,.061,.110,-.52,y,0,'hinge');
    rod([[-.51,h-.07,0],[-.18,h*.68,sway],[.57,.15,0]],.017,'skin');
    return;
  }
  const handrail=(x,t)=>[x,h-.124-.069*(1-t*t),sway*(1-t*t)];
  const top=Array.from({length:5},(_,i)=>handrail((i/4-.5)*length,i/2-1));
  rod(top,.038,'skin');
  for(const x of [-.52,.49]){
    const u=x/length*2;
    const [,,z]=handrail(x,u);
    rod([[x,0,sway],[x-.016,.92,sway*1.42],handrail(x,u)],.022,'skin');
    if(high){
      const strands=Array.from({length:25},(_,i)=>{
        const t=i/24,angle=t*21*Math.PI;
        return [x-.015*Math.sin(t*Math.PI)+Math.cos(angle)*.015,t*(h-.17),mix(sway,z,t)+Math.sin(angle)*.015];
      });
      rod(strands,.006,'strap');
      for(const y of [.056,.998,h-.184])ball(x,y,sway,.028,.034,.026,'skin');
    }
  }
}

export function ladder(k,item){
  const {box,beam,rod,move,high}=k;
  move(orient(item));
  const h=item.hanging?2.60:1.8,w=item.hanging?.53:.69,depth=item.hanging?.12:.54;
  for(const x of [-w/2,w/2]){
    if(item.hanging)rod([[x,0,0],[x*.97,h*.4,depth],[x,h,0]],.018,'skin');
    else beam([x,0,depth],[x,h,0],.043,'skin',.036,item.phase<6?(high?10:6):0);
  }
  const count=item.hanging?6:5;
  for(let j=0;j<count;j++){
    const t=(j+.58)/(count+.1),y=h*t,z=item.hanging?Math.sin(t*Math.PI)*depth:depth*(1-t);
    beam([-w/2,y,z],[w/2,y,z],item.hanging?.023:.045,item.hanging?'timber':'skin',item.hanging?.018:.038,high?9:6);
    if(high&&!item.hanging)for(const x of [-w/2,w/2])box(.112,.091,.072,x,y,z,'skin');
  }
}

export function curtain(k,item){
  const {patch,high,move,beam,rod}=k;
  const w=item.swag?1.16:.78,h=item.swag?1.88:Math.max(.87,item.height),xStart=-w/2;
  move(orient(item));
  const n=high?32:14,bands=[];
  const point=(i,t)=>{
    const u=i/n,fold=Math.sin(u*Math.PI*14)*(.024+.020*t),edge=Math.sin(u*Math.PI*7)*.025;
    const bottom=(item.swag?0:.095)*Math.sin(u*Math.PI)+edge;
    return [xStart+w*u,bottom*(1-t)+h*t,fold*(1-t*.68)];
  };
  for(let j=0;j<4;j++)for(let i=0;i<n;i++){
    const a=j/4,b=(j+1)/4;
    bands.push([point(i,a),point(i+1,a),point(i+1,b),point(i,b)]);
  }
  patch(bands);
  beam([xStart-.032,h+.022,0],[-xStart+.032,h+.022,0],.018,'trim',.018,high?10:6);
  if(item.swag)for(let j=0;j<3;j++){
    const y=h*.97-j*.094;
    rod([[xStart,y,.035],[xStart*.52,y-.122-.041*j,.059],[0,y-.172-.068*j,.065],[-xStart*.58,y-.124,.059],[-xStart,y,.034]],.018,'bronze');
  }
}

export { cylinder };
