import * as THREE from 'three';

const tau=2*Math.PI;

function revolve(k,profile,role,center=[0,0,0],axis='y',sides=k.high?24:12){
  const geometry=new THREE.LatheGeometry(profile.map(([r,y])=>new THREE.Vector2(r,y)),sides).toNonIndexed();
  if(axis==='z')geometry.rotateX(Math.PI/2);
  k.put(geometry,role,center);
}

function scroll(k,item){
  if(!item.rolled){
    k.move(item.axes[0]==='x'?0:1);
    const w=.45,d=.58;
    k.box(w,.018,d,0,.021,0,'parchment',.006);
    for(const x of [-.223,.223]){
      const profile=[[0,-.29],[.018,-.29],[.039,-.263],[.041,.248],[.022,.29],[0,.29]];
      revolve(k,profile,'parchment',[x,.048,0],'z');
    }
    for(let row=0;row<6;row++){
      const span=.23+(row%3)*.029;
      k.box(span,.004,.013,(span-.29)*.38,.032,-.182+row*.049,'ink',0);
    }
    k.box(.056,.006,.04,.105,.037,.18,'red',.004);
    k.beam([.10,.025,.18],[.14,.025,.29],.011,'ribbon',.009,6);
    return;
  }
  k.move(item.axes[0]==='x'?1:0);
  const L=.49+(item.phase%4)*.009,R=.064+(item.sourceCoverage-.35)*.029;
  const end=L*.5;
  const shape=[[.018,-end],[R*.65,-end],[R,-end+.026],[R*.93,-end+.065],
    [R*.83,.015],[R,.19],[R*.87,end],[.019,end],[.013,end-.029],[.013,-end+.028],[.018,-end]];
  revolve(k,shape,'parchment',[0,.081,0],'z');
  const strapW=.048+(Math.floor((item.phase-0x1F2D)/4)%3)*.006;
  const strap=[[-1,R*.95],[-.82,R*1.05],[.82,R*1.05],[1,R*.95]].map(([z,r])=>[r,z*strapW/2]);
  revolve(k,strap,'ribbon',[0,.081,0],'z',k.high?20:10);
  for(const sign of [-1,1]){
    k.rod([[0,.139,0],[sign*.048,.164,.015],[sign*.065,.137,.047]],.009,'ribbon');
    if(k.high){
      const path=Array.from({length:19},(_,i)=>{
        const a=i/18*tau*1.25,r=R*(.33+.53*i/18);
        return [r*Math.cos(a),.081+r*Math.sin(a),sign*(end-.002)];
      });
      k.rod(path,.0036,'paperEdge');
    }
  }
  k.ball(0,.148,.012,.023,.018,.020,'ribbon',false,true);
}

function bedroll(k,item){
  // X is the join axis in object space. Both halves have the same height at their join.
  k.move(item.bridgeAxis==='x'?0:1);
  const sign=item.bridgeAxis==='x'?(item.seam==='positive'?1:-1):(item.seam==='positive'?-1:1);
  const half=.58, side=.545;
  const segments=k.high?12:6, positions=[], uv=[], indices=[];
  for(let j=0;j<=segments;j++)for(let i=0;i<=segments;i++){
    const u=i/segments,v=j/segments;
    const x=(u*2-1)*half,z=(v*2-1)*side;
    const border=Math.sin(Math.PI*v)**.5;
    const seamDistance=(half-sign*x)/(2*half);
    const ridges=Math.sin(u*11+v*6+item.phase*.6)*Math.sin(Math.PI*v);
    const y=.039 + .025*border + seamDistance*.024*ridges;
    positions.push(x,y,z);uv.push(u,v);
  }
  for(let v=0;v<segments;v++)for(let u=0;u<segments;u++){
    const a=v*(segments+1)+u,b=a+1,c=a+segments+1,d=c+1;
    indices.push(a,c,b,b,c,d);
  }
  const surface=new THREE.BufferGeometry();
  surface.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  surface.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  surface.setIndex(indices);surface.computeVertexNormals();
  k.put(surface.toNonIndexed(),'bedcloth');
  surface.dispose();
  k.box(2*half,.039,2*side,0,.020,0,'bedcloth',0);
  for(const z of [-side+.011,side-.011])k.box(2*half,.021,.022,0,.037,z,'hem',0);
  k.box(.024,.027,side*1.98,-sign*(half-.012),.046,0,'hem',0);
  if(k.high) for(let j=0;j<11;j++){
    const z=(j/10-.5)*.98;
    k.box(.027,.006,.015,-sign*(half-.027),.068,z,'paperEdge',0);
  }
}

function crystal(k,item){
  const base=.137,h=[.26,.34,.28][item.phase-0x1F1C];
  k.box(base*1.9,.039,base*1.9,0,.022,0,'basalt',.009);
  k.box(base*1.54,.038,base*1.54,0,.059,0,'brass',.007);
  const sections=[0,.05,.14,h], radii=[.055,.085,.049,0];
  const sides=k.high?7:5;
  const ring=sections.map((y,j)=>Array.from({length:sides},(_,i)=>{
    const a=i*tau/sides+.23*(item.phase%4);
    return [Math.cos(a)*radii[j]+y*.09,.070+y,Math.sin(a)*radii[j]];
  }));
  const positions=[],uv=[];
  for(let j=0;j<ring.length-1;j++)for(let i=0;i<sides;i++){
    const edge=(i+1)%sides;
    const points=j===ring.length-2?[ring[j][i],ring[j+1][i],ring[j][edge]]:
      [ring[j][i],ring[j+1][i],ring[j][edge],ring[j][edge],ring[j+1][i],ring[j+1][edge]];
    for(const point of points){
      positions.push(...point);
      uv.push(point[0]*3+.5,point[1]*2);
    }
  }
  const face=new THREE.BufferGeometry();
  face.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  face.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  face.computeVertexNormals();
  k.put(face,'violetCrystal');
  const bottom=new THREE.CircleGeometry(.055,sides).toNonIndexed();
  bottom.rotateX(Math.PI/2);
  k.put(bottom,'violetCrystal',[0,.070,0]);
}

function skull(k,item){
  // The ordinary-item animation contains four rolled poses of the same prop.
  const pose=item.phase-0x1F1F;
  const angle=[-.34,.42,1.45,-1.43][pose];
  const tilt=new THREE.Quaternion().setFromEuler(new THREE.Euler(-.61,.68,angle,'YXZ'));
  const y=.24;
  const local=(point)=>new THREE.Vector3(...point).applyQuaternion(tilt).add(new THREE.Vector3(0,y,0)).toArray();
  k.move(0);
  const oval=(p,size,role)=>{
    const sphere=new THREE.SphereGeometry(1,k.high?22:13,k.high?17:9).toNonIndexed();
    sphere.scale(...size);
    k.put(sphere,role,local(p),tilt);
  };
  oval([0,.058,-.021],[.153,.168,.139],'skin');
  oval([0,-.057,.082],[.126,.106,.098],'skin');
  oval([0,-.155,.076],[.092,.068,.088],'rimstone');
  for(const x of [-.073,.073]){
    oval([x,-.041,.154],[.047,.035,.018],'shadow');
    oval([x,-.01,.114],[.070,.024,.035],'rimstone');
  }
  oval([0,-.086,.168],[.024,.027,.019],'shadow');
  for(let i=0;i<(k.high?7:4);i++){
    const n=k.high?7:4,x=(i-(n-1)/2)*.025;
    oval([x,-.148,.156-.9*x*x],[.015,.020,.015],'ivory');
  }
}

function sign(k,item){
  k.move(item.axes[0]==='x'?0:1);
  const w=.62,h=.47;
  k.box(w,h,.048,0,.29,0,'timber',.012);
  for(const sign of [-1,1]){
    k.box(w+.015,.046,.071,0,.29+sign*.219,.023,'rimwood',.008);
    k.box(.041,h-.05,.056,sign*.292,.29,.020,'rimwood',.008);
    for(const y of [.125,.455]) k.ball(sign*.252,y,.054,.018,.015,.012,'brass',true);
  }
  for(const x of [-.18,.18])k.box(.061,.29,.037,x,.30,-.037,'hinge',.006);
  const icon=new THREE.BoxGeometry(.103,.103,.013).toNonIndexed();
  icon.rotateZ(Math.PI*.25);
  k.put(icon,'signgold',[0,.311,.036]);
  for(const x of [-.133,.133])k.box(.083,.012,.012,x,.301,.035,'parchment',.001);
  if(k.high)k.box(.216,.009,.009,0,.204,.035,'signgold',.001);
}

function pedestal(k,item){
  const rise=item.height||1.008;
  const profile=[[.18,0],[.18,.055],[.153,.068],[.151,.13],[.116,.155],[.099,.22],
    [.087,rise-.24],[.108,rise-.15],[.15,rise-.12],[.151,rise-.057],[.176,rise-.045],[.176,rise]];
  // Inset the shaft between square plates rather than rotating the slab with the camera.
  revolve(k,profile,'skin',[0,0,0],'y',k.high?12:6);
  k.box(.35,.060,.35,0,.030,0,'rimstone',.008);
  k.box(.31,.071,.31,0,rise-.018,0,'rimstone',.007);
  if(k.high)for(let i=0;i<8;i++){
    const a=i*tau/8,x=.091*Math.cos(a),z=.091*Math.sin(a);
    k.beam([x,.25,z],[x,rise-.192,z],.009,'relief',.009,6);
  }
}

function brazier(k,item){
  const y=.05,r=.28;
  const bowl=[[0,0],[.11,0],[.16,.04],[.21,.084],[r,.153],[r,.193],[r-.025,.198],
    [r-.047,.175],[.18,.104],[.11,.064],[0,.065]];
  revolve(k,bowl,'skin',[0,y,0]);
  revolve(k,[[.272,.184],[.288,.184],[.288,.205],[.272,.205],[.272,.184]],'iron',[0,y,0]);
  for(let i=0;i<7;i++){
    const a=i*2.4,s=i===0?0:.076+(.1*k.random(i));
    k.ball(Math.cos(a)*s,.147+ k.random(i+13)*.07,Math.sin(a)*s,.065,.044,.064,i%3?'embertex':'charcoal',true);
  }
  for(let i=0;i<3;i++){
    const a=i*tau/3,h=.10+k.random(i)*.11;
    const flame=new THREE.ConeGeometry(.055,h,k.high?8:5).toNonIndexed();
    flame.rotateZ(.20*(i-1));
    k.put(flame,'flametex',[.087*Math.cos(a),.19+h*.4,.065*Math.sin(a)]);
  }
  for(let j=0;j<3;j++){
    const a=j*tau/3;
    k.beam([.08*Math.cos(a),.09,.08*Math.sin(a)],[.17*Math.cos(a),.013,.17*Math.sin(a)],.024,'iron',.017,6);
  }
}

function tools(k,item){
  const base=new THREE.IcosahedronGeometry(1,k.high?1:0);
  base.scale(.214,.074,.144);
  k.put(base,'rimstone',[0,.073,0]);
  for(let j=0;j<6;j++){
    const x=(j-2.5)*.049,z=(j%2-.5)*.079;
    const y=.39+k.random(j+4)*.21;
    k.beam([x*.69,.084,z],[x,y,z+.028],.014,'timber',.013, k.high?10:6);
    k.beam([x,y-.022,z+.026],[x,y+.065,z+.037],.017,j%3===0?'iron':'linen',.011,8);
  }
  for(const x of [-.107,.113]){
    k.beam([x,.03,.03],[x*.81,.19,.089],.018,'hinge',.023,8);
    k.box(.093,.036,.053,x*.78,.19,.086,'iron',.006);
  }
}

const forms={scroll,bedroll,crystal,skull,sign,pedestal,brazier,tools};
export function shape(kit,item){ forms[item.form](kit,item); }
