import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const circle = Math.PI * 2;
const v = p => new T.Vector3(...p);
const mix = T.MathUtils.lerp;
export const items = {
  'ref-01': {name:'悬挂骨架', camera:[.14,.19,1], pivot:'首节链环的顶端'},
  'ref-02': {name:'装箭皮背包', camera:[.19,.36,1], pivot:'包底接触面的中心'},
  'ref-03': {name:'蓝带双轴卷轴', camera:[.66,1.42,1.18], pivot:'平放时两卷之间的支承中心'},
};

function kit(high) {
  const parts = new Map();
  function add(role, geometry, position, rotation) {
    if (rotation) geometry.applyQuaternion(rotation);
    if (position) geometry.translate(...position);
    if (geometry.index) {
      const expanded = geometry.toNonIndexed();
      geometry.dispose();
      geometry = expanded;
    }
    if (!parts.has(role)) parts.set(role, []);
    parts.get(role).push(geometry);
  }
  function oval(role,p,r,rotation) {
    const g = new T.SphereGeometry(1,high?24:12,high?16:8);
    g.scale(...r);
    add(role,g,p,rotation);
  }
  function path(role,points,r,closed=false) {
    const curve = new T.CatmullRomCurve3(points.map(v),closed);
    add(role,new T.TubeGeometry(curve,high?Math.max(18,points.length*4):Math.max(10,points.length*2),r,high?10:6,closed));
  }
  function box(role,size,position,rotation) {
    add(role,new T.BoxGeometry(...size),position,rotation);
  }
  function lathe(role,points,p,axis='y') {
    const g = new T.LatheGeometry(points.map(x=>new T.Vector2(...x)),high?32:16);
    if(axis==='z')g.rotateX(Math.PI/2);
    add(role,g,p);
  }
  function segment(role,a,b,ra,rb=ra,sides=high?16:8) {
    const d = v(b).sub(v(a));
    const q = new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),d.clone().normalize());
    add(role,new T.CylinderGeometry(rb,ra,d.length(),sides),v(a).addScaledVector(d,.5).toArray(),q);
  }
  function plate(role,points,depth,position=[0,0,0],rotation,holes=[]) {
    const shape = new T.Shape(points.map(p=>new T.Vector2(...p)));
    shape.holes = holes.map(p=>new T.Path(p.map(x=>new T.Vector2(...x))));
    const g = new T.ExtrudeGeometry(shape,{depth,bevelEnabled:false});
    g.translate(0,0,-depth/2);
    add(role,g,position,rotation);
  }
  function finish() {
    return [...parts].map(([role,group])=>{
      const g = mergeGeometries(group);
      group.forEach(part=>part.dispose());
      return [role,g];
    });
  }
  return {add,oval,path,box,lathe,segment,plate,finish,high};
}

function ellipse(count,fn) {
  return Array.from({length:count},(_,i)=>fn(i*circle/count));
}

function skeleton(k) {
  const view=v(items['ref-01'].camera).normalize();
  const right=new T.Vector3(0,1,0).cross(view).normalize();
  const up=view.clone().cross(right);
  // Landmarks were read from the supplied PNG. Depth follows the anatomical pose.
  const at=(x,y,d=0)=>right.clone().multiplyScalar((x-82)*.0062)
    .addScaledVector(up,(7-y)*.0062).addScaledVector(view,d).toArray();
  const rod=(points,r,role='bone',loop=false)=>k.path(role,points.map(p=>at(...p)),r,loop);
  function longBone(a,b,r) {
    const start=v(at(...a)),end=v(at(...b)),axis=end.clone().sub(start);
    const length=axis.length();
    const q=new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),axis.normalize());
    const profile=[[0,-r*.35],[r*1.28,0],[r*1.15,length*.10],[r*.66,length*.25],
      [r*.63,length*.50],[r*.78,length*.74],[r*1.22,length*.92],[r*1.38,length],[0,length+r*.28]];
    const g=new T.LatheGeometry(profile.map(p=>new T.Vector2(...p)),k.high?24:12);
    k.add('bone',g,start.toArray(),q);
    // Paired distal condyles sit beside the shaft.
    for(const sign of [-1,1]){
      const point=new T.Vector3(sign*r*.49,-r*.12,0).applyQuaternion(q).add(end).toArray();
      k.oval('bone',point,[r*.76,r*.74,r*.87],q);
    }
  }

  for(let j=0;j<7;j++){
    const wide=.0125;
    const center=at(82+j*.15,12+j*8,-.012);
    const links=ellipse(16,a=>[center[0]+(j%2===0?Math.cos(a)*wide:0),
      center[1]+Math.sin(a)*.032,center[2]+(j%2?Math.cos(a)*wide:0)]);
    k.path('chain',links,.0042,true);
  }
  const bodyAngle=-.58;
  const q=new T.Quaternion().setFromEuler(new T.Euler(.02,bodyAngle,.18,'YXZ'));
  const skull=v(at(68,116,.056));
  function head(p){return v(p).applyQuaternion(q).add(skull).toArray();}
  k.oval('bone',head([.009,.022,-.039]),[.091,.089,.086],q);
  for(const sign of [-1,1]){
    k.oval('bone',head([sign*.061,-.040,.040]),[.031,.032,.031],q);
    k.oval('recess',head([sign*.040,-.003,.058]),[.019,.016,.009],q);
  }
  const face=[[-.084,.052],[-.066,.078],[.059,.076],[.078,.041],[.069,-.034],[.035,-.084],[-.045,-.077],[-.075,-.035]];
  const socket=x=>ellipse(18,a=>[x+.022*Math.cos(a),.005+.019*Math.sin(a)]).reverse();
  k.plate('bone',face,.024,head([0,-.008,.055]),q,[socket(-.040),socket(.039)]);
  k.plate('recess',[[-.012,-.013],[.013,-.013],[.0,.013]],.008,head([0,-.036,.073]),q);
  const jaw=[[-.066,-.039,.035],[-.063,-.095,.054],[-.039,-.103,.095],[0,-.107,.106],
    [.036,-.095,.095],[.062,-.084,.052],[.063,-.044,.038]];
  k.path('bone',jaw.map(head),.012);
  for(let i=0;i<(k.high?9:5);i++){
    const n=k.high?9:5,x=-.036+.072*i/(n-1),z=.090-2.7*x*x;
    k.oval('bone',head([x,-.071,z]),[.028/n,.011,.008],q);
  }

  const spine=[[67,137,-.022],[67,148,-.059],[64,162,-.066],[59,177,-.045],[56,194,-.036],[61,207,-.026]];
  rod(spine,.022);
  for(let i=0;i<11;i++){
    const py=139+i*6.15, px=67-(py-139)*.15;
    k.oval('bone',at(px,py,-.060),[.027,.015,.032]);
    if(k.high) k.segment('bone',at(px,py,-.077),at(px+2,py+3,-.113),.010,.006);
  }
  const yaw=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),bodyAngle);
  function thorax(x,y,p){return v(p).applyQuaternion(yaw).add(v(at(x,y,-.038))).toArray();}
  for(let i=0;i<7;i++){
    const py=145+i*5.25,px=67-i*1.8;
    const radius=[.058,.083,.103,.113,.106,.090,.071][i];
    for(const s of [-1,1]){
      const pts=[[0,0,-.025],[s*radius*.84,.005,.006],[s*radius,-.019,.078],
        [s*radius*.68,-.036,.120],[s*radius*.15,-.052,.132]];
      k.path('bone',pts.map(p=>thorax(px,py,p)),.0083);
    }
  }
  rod([[62,148,.108],[56,157,.111],[52,166,.106],[51,173,.101]],.013);
  rod([[55,148,.083],[67,144,.082],[80,139,.025]],.012);
  rod([[55,148,.080],[48,146,.028],[47,148,.005]],.010);

  const shoulder=[80,139,.013],elbow=[101,101,.030],wrist=[85,70,.056];
  longBone(shoulder,elbow,.020);
  longBone([99,101,.018],[83,73,.045],.012);
  longBone([102,100,.045],[87,72,.069],.010);
  k.oval('bone',at(...wrist),[.027,.024,.021]);
  for(let f=0;f<(k.high?4:3);f++){
    rod([[82+f*1.8,73,.046],[77+f*2,67,.063],[79+f*1.2,62,.080],[82+f*1.4,65,.093]],.0045);
  }
  longBone([49,146,-.082],[45,165,-.105],.014);
  longBone([45,165,-.105],[48,186,-.083],.011);
  rod([[48,183,-.083],[46,191,-.060],[47,194,-.046]],.010);

  for(const s of [-1,1]){
    k.oval('bone',at(61+s*10,203,s*.054),[.049,.036,.031],yaw);
    rod([[58+s*11,201,s*.057],[61+s*13,209,s*.045],[60+s*10,222,s*.032],
      [58+s*3,224,.042],[57,216,.070],[60+s*6,206,.065]],.015);
  }
  const bentHip=[48,205,-.013],bentKnee=[13,218,.086],bentAnkle=[53,277,.101];
  const straightHip=[72,211,.015],straightKnee=[74,266,.039],straightAnkle=[70,283,.038];
  longBone(bentHip,bentKnee,.023);
  longBone(straightHip,straightKnee,.022);
  longBone(straightKnee,straightAnkle,.015);
  longBone([76,264,.024],[72,282,.022],.010);
  rod([[70,283,.040],[69,287,.063],[66,289,.093]],.012);
  longBone(bentKnee,bentAnkle,.019);
  const leatherA=at(23,232,.096),leatherB=at(55,281,.101);
  k.segment('boot',leatherA,leatherB,.035,.031);
  k.oval('boot',at(49,286,.104),[.040,.032,.030],q);
  const foot=v(at(41,296,.139)).sub(v(at(54,282,.101))).normalize();
  const tilted=new T.Quaternion().setFromUnitVectors(new T.Vector3(0,0,1),foot);
  k.oval('boot',at(40,294,.127),[.035,.024,.067],tilted);
  k.oval('sole',at(36,301,.136),[.036,.010,.072],tilted);
  for(let j=0;j<5;j++){
    const t=(j+1)/6;
    const p=v(leatherA).lerp(v(leatherB),t);
    const a=v(leatherA).lerp(v(leatherB),t+.041);
    k.segment('bootBand',p.toArray(),a.toArray(),.039,.038);
  }
}

function ringMesh(k,role,rings,capBottom=false,capTop=false) {
  const p=[],uv=[],normals=[];
  const n=rings[0].length;
  const tri=(a,b,c,coords,smooth)=>{
    p.push(...a,...b,...c);uv.push(...coords.flat());
    normals.push(...smooth.flat());
  };
  const normal=(row,i)=>{
    const ring=rings[row],before=rings[Math.max(0,row-1)],after=rings[Math.min(rings.length-1,row+1)];
    const tangent=v(ring[(i+1)%n]).sub(v(ring[(i+n-1)%n]));
    return v(after[i]).sub(v(before[i])).cross(tangent).normalize().toArray();
  };
  for(let j=0;j<rings.length-1;j++)for(let i=0;i<n;i++){
    const next=(i+1)%n,u=i/n,u1=(i+1)/n,y=j/(rings.length-1),y1=(j+1)/(rings.length-1);
    const a=rings[j][i],b=rings[j][next],c=rings[j+1][i],d=rings[j+1][next];
    tri(a,c,b,[[u,y],[u,y1],[u1,y]],[normal(j,i),normal(j+1,i),normal(j,next)]);
    tri(b,c,d,[[u1,y],[u,y1],[u1,y1]],[normal(j,next),normal(j+1,i),normal(j+1,next)]);
  }
  const cap=(ring,reverse)=>{
    for(let i=1;i<n-1;i++){
      const a=ring[0],b=ring[i],c=ring[i+1];
      const flat=[0,reverse?1:-1,0];
      tri(a,reverse?c:b,reverse?b:c,[[.5,.5],[.2,.2],[.8,.8]],[flat,flat,flat]);
    }
  };
  if(capBottom)cap(rings[0],false);
  if(capTop)cap(rings.at(-1),true);
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(p,3));
  g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  g.setAttribute('normal',new T.Float32BufferAttribute(normals,3));
  k.add(role,g);
}

function pack(k) {
  const count=k.high?48:24;
  const bag=(rx,rz,y,variation=0)=>ellipse(count,a=>{
    const x=Math.cos(a)*rx*(1+variation*Math.cos(3*a+.2));
    const folds=.026*Math.sin(3*a+y*19)*Math.sin(Math.PI*Math.min(y/.43,1));
    const z=Math.sin(a)*(rz+folds)*(1+variation*Math.sin(4*a+1));
    return [x,y+Math.max(0,y-.35)*.32*Math.cos(a*2+1.2),z];
  });
  const lip=bag(.244,.151,.447,.06);
  const inner=bag(.198,.114,.427,.05);
  ringMesh(k,'hide',[bag(.184,.119,0,.04),bag(.255,.145,.035,.07),bag(.279,.171,.113,.07),
    bag(.271,.165,.192,.09),bag(.241,.154,.31,.05),bag(.225,.138,.403,.05),lip],true);
  ringMesh(k,'lining',[lip,inner,bag(.175,.095,.342,.05),bag(.138,.077,.084,.04)],false,true);
  k.path('rim',lip.filter((_,i)=>i%(k.high?3:2)===0),.024,true);
  k.path('rim',bag(.241,.157,.377,.05).slice(1,Math.floor(count/2)-1),.012);
  for(const s of [-1,1]){
    const x=s*.156,y=.209;
    const strap=[[s*.175,.401,.100],[s*.162,.355,.144],[x,.251,.163],
      [x,.145,.166],[s*.143,.071,.146],[s*.122,.039,.126]];
    const left=strap.map(([a,b,c])=>[a-.026,b,c]);
    const right=strap.map(([a,b,c])=>[a+.026,b,c]);
    const outline=[...left,...right.reverse(),left[0]];
    k.path('strap',strap,.023);
    if(k.high)k.path('thread',outline.filter((_,i)=>i!==6&&i!==12),.0022);
    k.path('strap',[[s*.158,.396,-.088],[s*.190,.329,-.158],[s*.202,.212,-.211],
      [s*.191,.098,-.184],[s*.146,.047,-.124]],.021);
    const w=.031,h=.047,z=.190;
    k.path('buckle',[[x-w,y-h,z],[x+w,y-h,z],[x+w,y+h,z],[x-w,y+h,z]],.0068,true);
    k.segment('buckle',[x,y-h*.64,z+.006],[x,y+h*.70,z+.006],.0047);
  }
  k.path('rim',[[.063,.034,.142],[.079,.085,.166],[.085,.159,.169],[.074,.225,.170],[.066,.285,.16]],.005);
  for(let j=0;j<7;j++){
    const y=.072+j*.026,x=.073+.014*Math.sin(j*.48);
    k.path('thread',[[x-.018,y-.006,.165],[x,y,.176],[x+.012,y+.006,.166]],.0029);
  }

  const shafts=[
    [-.166,-.030,.806],[-.107,.038,.837],[-.053,-.046,.855],[.015,.050,.861],
    [.072,-.035,.835],[.130,.031,.840],[.173,-.047,.818],[-.078,-.087,.823],[.074,-.093,.821]
  ];
  for(const [i,[x,z,h]] of shafts.entries()){
    const start=[x*.67,.191,z*.70],end=[x,h,z];
    k.segment('shaft',start,end,.009,.009);
    for(const y of [h-.207,h-.025]) k.segment('binding',[x,y-.006,z],[x,y+.005,z],.0135);
    for(let f=0;f<(k.high?3:2);f++){
      const q=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),i*.34+f*circle/3);
      k.plate(f%2?'featherDark':'feather',[[0,-.195],[.029,-.166],[.041,-.085],[.036,-.039],
        [.024,-.051],[.002,-.143]],.0028,[x,h,z],q);
    }
  }
}

function scroll(k) {
  const r=.065, length=.400, halfGap=.072, cy=.080;
  const steps=k.high?70:34;
  for(const side of [-1,1]){
    const center=side*halfGap;
    const paper=Array.from({length:steps+1},(_,i)=>{
      const t=i/steps, a=t*circle*1.60-.74, radius=r*(1-.64*t);
      return [center+side*Math.cos(a)*radius,cy+Math.sin(a)*radius,a];
    });
    const edge=(delta)=>paper.map(([x,y,a])=>[x+side*delta*Math.cos(a),y+delta*Math.sin(a)]);
    k.plate('paper',[...edge(.002),...edge(-.002).reverse()],length,[0,0,side*.008]);
    const z=side*.008;
    k.lathe('wood',[[0,-.263],[.018,-.263],[.022,-.252],[.022,-.237],[.020,-.220],
      [.018,-.195],[.017,.194],[.020,.213],[.022,.224],[.022,.248],[.016,.258],[0,.258]],[center,cy,z],'z');
    for(const end of [-1,1]){
      const t=.205*end;
      k.lathe('collar',[[.016,t-.010],[.034,t-.011],[.039,t-.005],[.039,t+.003],
        [.033,t+.011],[.016,t+.010],[.016,t-.010]],[center,cy,z],'z');
      if(k.high)k.path('paperEdge',paper.filter((_,i)=>i%3===0)
        .map(([x,y])=>[x,y,z+.202*end]),.0019);
    }
  }
  k.plate('paper',[[-.120,.063],[-.048,.054],[0,.058],[.046,.053],[.120,.066],[.120,.060],
    [.046,.048],[0,.052],[-.048,.048],[-.120,.056]],length*.975);
  const loop=r=>ellipse(k.high?64:32,a=>{
    const x=Math.cos(a);
    return [(x<0?-halfGap:halfGap)+r*x,cy+r*Math.sin(a)];
  });
  k.plate('ribbon',loop(.077),.041,[0,0,.007],undefined,[loop(.070).reverse()]);
  k.path('ribbon',[[-.009,.154,.015],[-.035,.161,.052],[-.052,.145,.053],[-.025,.147,.026],[-.009,.154,.015]],.008);
  k.path('ribbon',[[-.005,.149,.013],[.026,.143,.041],[.047,.130,.038],[.024,.140,.023],[-.005,.149,.013]],.007);
  k.plate('ribbon',[[-.009,.156],[.013,.151],[.064,.114],[.067,.092],[.048,.106],[.021,.138]],.025,[0,0,.031]);
}

export function shape(id,high) {
  const k=kit(high);
  ({'ref-01':skeleton,'ref-02':pack,'ref-03':scroll})[id](k);
  return k.finish();
}
