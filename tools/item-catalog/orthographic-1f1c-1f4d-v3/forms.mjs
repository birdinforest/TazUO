import * as THREE from 'three';

const tau=2*Math.PI;

function revolve(k,profile,role,center=[0,0,0],axis='y',sides=k.high?24:12){
  const geometry=new THREE.LatheGeometry(profile.map(([r,y])=>new THREE.Vector2(r,y)),sides).toNonIndexed();
  if(axis==='z')geometry.rotateX(Math.PI/2);
  k.put(geometry,role,center);
}

function solidSection(k,xy,depth,role,at=[0,0,0],holes=[]){
  const path=list=>list.map(([x,y])=>new THREE.Vector2(x,y));
  const shape=new THREE.Shape(path(xy));
  shape.holes=holes.map(points=>new THREE.Path(path(points)));
  const g=new THREE.ExtrudeGeometry(shape,{depth,bevelEnabled:false});
  g.translate(0,0,-depth/2);
  k.put(g,role,at);
}

function scroll(k,item){
  const d=item.shapePlan.dimensions, rolled=item.rolled;
  const width=rolled?d.rollSeparation:d.sheetWidth;
  const radius=d.rollRadius, length=d.rollLength,sides=k.high?58:26;
  const y=radius+.010, thick=d.paperThickness;
  k.move(item.axes[0]==='x'?1:0);
  // Each continuous paper lip leaves the spiral at the inside edge toward the web.
  for(const sign of [-1,1]){
    const samples=Array.from({length:sides+1},(_,i)=>{
      const t=i/sides, angle=t*tau*1.82-.71,r=radius*(1-.78*t);
      return [sign*(width*.5-r*Math.cos(angle)),y+r*Math.sin(angle),angle];
    });
    const sheet=delta=>samples.map(([x,h,a])=>[x-sign*delta*Math.cos(a),h+delta*Math.sin(a)]);
    const section=[...sheet(thick/2),...sheet(-thick/2).reverse()];
    solidSection(k,section,length*(sign<0?1:.975),'parchment',[0,0,sign*.007]);
    if(k.high){
      for(const z of [-1,1]){
        const end=length*(sign<0?1:.975)*.5*z+sign*.007;
        const spiral=samples.filter((_,i)=>i%3===0).map(([x,h])=>[x,h,end+.0014*z]);
        k.rod(spiral,.0014,'paperEdge');
      }
    }
  }
  // The two tails continue into one slightly vaulted paper web.
  const a=width*.5, joinY=y-radius*.65;
  const ymid=joinY+(rolled?.011:.005);
  solidSection(k,[[-a,joinY],[-a*.5,ymid],[0,ymid+.002],[a*.5,ymid],[a,joinY],
    [a,joinY-thick],[a*.5,ymid-thick],[0,ymid+.002-thick],[-a*.5,ymid-thick],[-a,joinY-thick]],length*.964,'parchment');
  if(!rolled){
    for(let row=0;row<7;row++){
      const z=-.155+row*.044;
      const lens=row%3===0?[.062,.086,.046]:[.112,.077,.057];
      let x=-.128;
      for(const run of lens){
        k.box(run,.004,.0055,x+run*.5,ymid+.004,z,'ink',0);
        x+=run+.012;
      }
    }
    const seal=new THREE.CylinderGeometry(.026,.025,.009,k.high?17:9).toNonIndexed();
    k.put(seal,'red',[-.119,ymid+.007,.058]);
    k.rod([[-.119,ymid,.058],[-.164,ymid-.004,.084],[-.253,.012,.132]],.010,'blueRibbon');
    return;
  }
  const oval=(r)=>Array.from({length:k.high?32:16},(_,i)=>{
    const angle=i*tau/(k.high?32:16);
    return [Math.cos(angle)*((1+.6*Math.abs(Math.cos(angle)))*width*.40+r)+0.002,y+Math.sin(angle)*r];
  });
  solidSection(k,oval(radius*1.04),d.strapWidth,'ribbon',[0,0,.007],[oval(radius*.967).reverse()]);
  k.rod([[0,y+radius,.02],[-.029,y+.064,.051],[-.044,y+.048,.091]],.007,'ribbon');
  k.rod([[0,y+radius,.02],[.037,y+.065,.042],[.055,y+.030,.075]],.007,'ribbon');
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

function prism(k,ringSpecs,role){
  const sides=ringSpecs[0][2].length, data=[],uv=[];
  const rings=ringSpecs.map(([y,scale,polygon,x=0,z=0])=>polygon.map(([u,v])=>[x+u*scale,y,z+v*scale]));
  const triangle=(a,b,c)=>{
    for(const v of [a,b,c]){data.push(...v);uv.push(.5+v[0]*2.1,.22+v[1]*1.62);}
  };
  for(let row=0;row<rings.length-1;row++)for(let i=0;i<sides;i++){
    const n=(i+1)%sides,a=rings[row][i],b=rings[row][n],c=rings[row+1][i],d=rings[row+1][n];
    triangle(a,c,b);triangle(b,c,d);
  }
  for(let n=1;n<sides-1;n++){
    triangle(rings[0][0],rings[0][n],rings[0][n+1]);
    triangle(rings.at(-1)[0],rings.at(-1)[n+1],rings.at(-1)[n]);
  }
  const geo=new THREE.BufferGeometry();
  geo.setAttribute('position',new THREE.Float32BufferAttribute(data,3));
  geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  geo.computeVertexNormals();
  k.put(geo,role);
}

function crystal(k,item){
  const dim=item.shapePlan.dimensions, i=item.phase-0x1F1C;
  const w=dim.baseWidth/2,d=dim.baseDepth/2,b=dim.baseHeight;
  const square=[[-w,-d],[w,-d],[w,d],[-w,d]];
  prism(k,[[0,.79,square],[.015,.99,square],[b-.011,1,square],[b,.89,square]],'basalt');
  for(const sign of [-1,1]){
    k.box(.203,.018,.025,0,b+.006,sign*.091,'socket',.002);
    k.box(.023,.018,.158,sign*.093,b+.006,0,'socket',.002);
  }
  const main=dim.mainHeight[i], mainWidth=dim.mainBase[i];
  const footprint=[[-.50,-.17],[-.27,-.52],[.23,-.44],[.53,-.08],[.43,.32],[-.13,.52],[-.45,.27]].map(([u,v])=>[u*mainWidth,v*mainWidth]);
  const mainLevels=[[b,.91,footprint,0,-.018],[b+.043,1.18,footprint,.001,-.015],
    [b+.133,.83,footprint,0,-.013],[b+main*.73,.60,footprint,-.006,-.014],
    [b+main*.92,.31,footprint,-.002,-.012],[b+main,.072,footprint,.004,-.017]];
  prism(k,mainLevels,'violetCrystal');
  for(const [n,sign] of [-1,1].entries()){
    const y=dim.shoulder[i]+n*.017,x=sign*.054,z=n===0?.018:.032;
    const short=[[-.018,0],[-.005,-.018],[.015,-.013],[.018,.009],[0,.020]];
    prism(k,[[b,1,short,x,z],[b+.025,1.12,short,x,z],[b+y,.63,short,x+sign*.004,z+.002],
      [b+y+.041,.08,short,x-sign*.008,z]],n===0?'violetEdge':'violetDeep');
  }
  if(k.high){
    const line=[[-.014,b+.055,.032],[-.017,b+.145,.024],[-.018,b+main*.86,.005]];
    k.rod(line,.0022,'violetEdge');
    k.box(.023,.008,.012,.075,b+.018,.072,'rimstone',.002);
  }
}

function skullMeshes(k, dims, rotate, move, role='ivory', detail=k.high){
  const {vaultRadii,vaultCenter}=dims;
  const point=(p)=>new THREE.Vector3(...p).applyQuaternion(rotate).add(new THREE.Vector3(...move)).toArray();
  const oval=(p,extent,mat=role)=>{
    const g=new THREE.SphereGeometry(1,detail?24:12,detail?20:12).toNonIndexed();
    g.scale(...extent);
    k.put(g,mat,point(p),rotate);
  };
  const arch=(p,r,mat=role)=>k.rod(p.map(point),r,mat);
  oval(vaultCenter,vaultRadii);
  for(const side of [-1,1]){
    const socket=[side*.061,-.023,.103];
    oval([side*.078,-.043,.046],[.057,.070,.079]);
    oval([side*.061,-.077,.077],[.051,.052,.067]);
    oval(socket,[dims.orbitRadii[0]*.82,dims.orbitRadii[1]*.79,.013],'shadow');
    const tr=Array.from({length:13},(_,i)=>{
      const a=i/12*tau;
      return [socket[0]+Math.cos(a)*.044,socket[1]+Math.sin(a)*.034,socket[2]+.011+.013*Math.sin(a)];
    });
    arch(tr,.012);
    arch([[side*.091,-.045,.033],[side*.093,-.103,.025],[side*.079,-.142,.043],
      [side*.051,-.153,.114],[0,-.149,.137]],.018);
  }
  oval([0,-.081,.117],[.068,.041,.034]);
  oval([0,-.063,.137],[.021,.023,.011],'shadow');
  const count=detail?9:5;
  for(let i=0;i<count;i++){
    const x=(i/(count-1)-.5)*.106,z=.146-5*x*x;
    oval([x,-.112,z],[.052/count,.012,.011]);
    if(detail)oval([x,-.132,z-.003],[.052/count,.009,.010]);
  }
}

function skull(k,item,canonical){
  const pose=item.phase-0x1F1F;
  const rotate=new THREE.Quaternion();
  if(!canonical){
    const roll=new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,0,1),item.poseRollRad);
    const pitch=new THREE.Quaternion().setFromEuler(new THREE.Euler([.79,.77,.87,.91][pose],pose%2?.13:-.13,0,'YXZ'));
    rotate.setFromEuler(new THREE.Euler(-.66,Math.PI/4,0,'YXZ')).multiply(roll).multiply(pitch);
  }
  skullMeshes(k,item.shapePlan.dimensions,rotate,[0,.20,0]);
}

function longBone(k,a,b,radius,cap,role='bone'){
  k.beam(a,b,radius,role,radius*.92,k.high?14:8);
  for(const end of [a,b]){
    k.ball(...end,cap,cap*.91,cap*.77,role,false,true);
  }
  if(k.high){
    const m=a.map((v,i)=>(v+b[i])*.5);
    k.ball(...m,radius*1.08,radius*1.08,radius*1.08,role,false,true);
  }
}
function bonework(k,item){
  const p=item.profile, d=item.shapePlan.dimensions,n=item.phase;
  const quarter=item.axes[0]==='x'?1:0;
  k.move(quarter);
  const tube=(points,radius,role)=>{
    const spline=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...p)));
    k.put(new THREE.TubeGeometry(spline,24,radius,k.high?16:8,false).toNonIndexed(),role);
  };
  const ribCage=(x,y,z)=>{
    for(let j=0;j<5;j++){
      const z1=z+(j-2)*.054,w=.087+.028*Math.sin(j*Math.PI/5);
      tube([[x-w*.67,y+.01,z1],[x-w,y+.073,z1-.006],[x,y+.128,z1],
        [x+w,y+.075,z1+.011],[x+w*.62,y+.023,z1]],d.ribRadius,'bone');
    }
    longBone(k,[x,y+.11,z-.14],[x,y+.11,z+.14],.014,.015);
  };
  if(n>=0x1D8E&&n<=0x1D91){
    if(n%2===0){
      for(const sign of [-1,1]){
        const x=sign*.105;
        longBone(k,[x,.032,-.256],[x-sign*.032,.042,.229],.020,.024);
        k.ball(x+sign*.016,.046,-.212,.024,.031,.031,'bone',false,true);
      }
    }else{
      ribCage(0,.015,0);
      k.ball(.042,.065,-.206,.068,.062,.068,'bone');
      for(const sign of [-1,1])longBone(k,[sign*.141,.037,-.112],[sign*.161,.042,.173],.015,.022);
      tube([[-.09,.031,.104],[0,.067,.167],[.09,.031,.113]],.020,'bone');
    }
    return;
  }
  if(p.includes('skeleton')&&item.spriteHeightPx>50){
    const q=new THREE.Quaternion().setFromEuler(new THREE.Euler(-.24,quarter?-.18:.21,.16,'YXZ'));
    const dims={vaultCenter:[0,.029,-.015],vaultRadii:[.08,.084,.077],orbitRadii:[.024,.022]};
    // Model the hanging skull separately, so ribs and limbs retain depth in their rest pose.
    const crown=new THREE.SphereGeometry(1,k.high?20:12,k.high?16:10).toNonIndexed();
    crown.scale(...dims.vaultRadii);
    k.put(crown,'bone',[0,1.314,.02],q);
    k.ball(0,1.245,.066,.054,.058,.050,'bone');
    for(const a of [-1,1])k.ball(a*.035,1.273,.081,.018,.016,.013,'shadow');
    longBone(k,[0,.77,0],[0,1.245,0],.026,.032);
    k.beam([0,1.58,0],[0,1.40,0],.017,'iron',.016,8);
    for(const side of [-1,1]){
      const knee=side===1?[.116,.59,.209]:[-.092,.48,-.035];
      const ankle=side===1?[.075,.279,.035]:[-.111,.192,.039];
      longBone(k,[side*.061,.79,0],knee,.024,.032);
      longBone(k,knee,ankle,.021,.030);
      if(side===1){
        longBone(k,[.133,1.13,0],[.158,1.29,.015],.022,.026);
        longBone(k,[.158,1.29,.015],[.029,1.472,.015],.018,.023);
        k.beam([.045,.248,.019],[.102,.213,.094],.022,'timber',.018,6);
      }else{
        longBone(k,[-.132,1.13,0],[-.158,.944,.028],.021,.029);
        longBone(k,[-.158,.944,.028],[-.08,.835,.093],.017,.023);
      }
      for(let j=0;j<5;j++){
        const y=.88+j*.049;
        tube([[0,y,.005],[side*.109,y+.033,.018],[side*.133,y-.016,.084],[side*.047,y-.038,.150]],.013,'bone');
      }
    }
    if(p.includes('meat'))k.ball(.02,1.00,.089,.077,.113,.049,'red');
    return;
  }
  if(p==='rib cage'){ribCage(0,.022,0);return;}
  if(p==='jaw bone'||p==='pelvis bone'){
    tube([[-.108,.032,-.054],[-.119,.077,.039],[0,.097,.103],[.119,.071,.037],[.108,.029,-.060]],p==='jaw bone'?.022:.032,'bone');
    if(p==='pelvis bone')tube([[-.071,.050,-.033],[0,.064,-.087],[.071,.050,-.033]],.019,'bone');
    return;
  }
  if(p==='spine'){
    const path=t=>[.048*Math.sin(t*Math.PI*1.35)-.025,.039+.021*Math.sin(t*Math.PI),-.17+t*.34];
    tube(Array.from({length:8},(_,i)=>path(i/7)),.016,'bone');
    for(let j=0;j<8;j++){
      const [x,y,z]=path(j/7);
      k.ball(x,y,z,.022,.021,.018,'bone',false,true);
    }
    return;
  }
  if(p==='bone pile'||p==='skeleton'){
    ribCage(-.081,.010,-.075);
    if(p==='bone pile'){
      k.ball(.096,.057,.048,.068,.062,.054,'bone');
      for(const s of [-1,1]) k.ball(.093+s*.023,.057,.094,.010,.011,.008,'shadow');
    }
    for(let j=0;j<(n%4)+2;j++){
      const x=(k.random(j)-.5)*.44,z=(k.random(j+13)-.5)*.38;
      longBone(k,[x,.026,z],[x+.11,.039,z+.106],.015,.021);
    }
    return;
  }
  if(p==='bone shards'){
    for(let j=0;j<3;j++)longBone(k,[(j-1)*.106,.023,-.056+(j%2)*.04],
      [(j-1)*.112+.051,.033,.041+(j%2)*.03],.012,.017);
    return;
  }
  longBone(k,[0,.036,-.19],[.018,.051,.175],d.shaftRadius,d.distalRadius);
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
  const base=new THREE.IcosahedronGeometry(1,1);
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

const forms={scroll,bedroll,crystal,skull,sign,pedestal,brazier,tools,bonework};
export function shape(kit,item,{canonical=false}={}){ forms[item.form](kit,item,canonical); }
