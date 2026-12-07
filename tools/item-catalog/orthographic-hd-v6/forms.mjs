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
  const radius=d.rollRadius, length=d.rollLength*(rolled?.96:1),sides=k.high?58:26;
  const y=radius+.010, thick=d.paperThickness;
  k.move(rolled&&item.axes[0]==='x'?1:0);
  // Each continuous paper lip leaves the spiral at the inside edge toward the web.
  for(const sign of [-1,1]){
    const samples=Array.from({length:sides+1},(_,i)=>{
      const t=i/sides, angle=t*tau*1.82-.71,r=radius*(1-.78*t);
      return [sign*(width*.5-r*Math.cos(angle)),y+r*Math.sin(angle),angle];
    });
    const sheet=delta=>samples.map(([x,h,a])=>[x-sign*delta*Math.cos(a),h+delta*Math.sin(a)]);
    const section=[...sheet(thick/2),...sheet(-thick/2).reverse()];
    solidSection(k,section,length*(sign<0?1:.975),'parchment',[0,0,sign*.007]);
    const paperEnd=length*(sign<0?1:.975)/2;
    const shaftRadius=radius*.235;
    const spindleProfile=[[0,-paperEnd-.038],[shaftRadius*.76,-paperEnd-.038],
      [shaftRadius*1.26,-paperEnd-.031],[shaftRadius*.80,-paperEnd-.024],
      [shaftRadius*.80,-paperEnd-.009],[radius*.63,-paperEnd-.007],[radius*.69,-paperEnd+.003],
      [shaftRadius,-paperEnd+.013],[shaftRadius,paperEnd-.013],
      [radius*.68,paperEnd-.004],[radius*.62,paperEnd+.004],
      [shaftRadius*.83,paperEnd+.012],[shaftRadius*.83,paperEnd+.026],
      [shaftRadius*1.22,paperEnd+.029],[shaftRadius*.73,paperEnd+.037],[0,paperEnd+.037]];
    revolve(k,spindleProfile,'spindleWood',[sign*width*.5,y,sign*.007],'z',k.high?24:12);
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
    const width=a*1.44;
    const face=new THREE.PlaneGeometry(width,length*.90,k.high?8:2,k.high?8:2).toNonIndexed();
    face.rotateX(-Math.PI/2);
    const p=face.attributes.position;
    for(let i=0;i<p.count;i++){
      const x=Math.abs(p.getX(i));
      const h=x<a*.5?ymid+.002*(1-2*x/a):ymid+(joinY-ymid)*(x-a*.5)/(a*.5);
      p.setY(i,h+.0008);
    }
    face.computeVertexNormals();
    k.put(face,'scrollWriting');
    const seal=new THREE.CylinderGeometry(.026,.025,.009,k.high?17:9).toNonIndexed();
    k.put(seal,'red',[-.120,ymid+.007,.125]);
    k.rod([[-.120,ymid,.125],[-.146,ymid-.004,.178],[-.163,.011,.271]],.010,'blueRibbon');
    return;
  }
  const oval=(r)=>Array.from({length:k.high?32:16},(_,i)=>{
    const angle=i*tau/(k.high?32:16);
    return [Math.cos(angle)*((1+.6*Math.abs(Math.cos(angle)))*width*.40+r)+0.002,y+Math.sin(angle)*r];
  });
  solidSection(k,oval(radius*1.04),d.strapWidth,'ribbon',[0,0,.007],[oval(radius*.967).reverse()]);
  k.rod([[0,y+radius,.015],[-.022,y+.060,.032],[-.042,y+.058,.019],[-.026,y+.050,.009],[0,y+radius,.015]],.006,'ribbon');
  k.rod([[0,y+radius,.015],[.026,y+.057,.022],[.051,y+.053,.046],[.025,y+.052,.034],[0,y+radius,.015]],.006,'ribbon');
  k.rod([[0,y+radius,.02],[-.029,y+.058,.051],[-.041,y+.030,.074]],.0055,'ribbon');
}

function bedroll(k,item){
  // X is the join axis in object space. Both halves have the same height at their join.
  k.move(item.bridgeAxis==='x'?0:1);
  const sign=item.bridgeAxis==='x'?(item.seam==='positive'?1:-1):(item.seam==='positive'?-1:1);
  const half=.58, side=.545;
  const fabricHeight=(u,v)=>{
    const grid=item.hdFolds, x=Math.min(11,Math.floor(u*12)),z=Math.min(11,Math.floor(v*12));
    const i=u*12-x,j=v*12-z;
    const a=THREE.MathUtils.lerp(grid[z][x],grid[z][x+1],i);
    const b=THREE.MathUtils.lerp(grid[z+1][x],grid[z+1][x+1],i);
    const join=(sign>0?1-u:u);
    return .041+.017*Math.sin(Math.PI*v)**.5+.020*THREE.MathUtils.lerp(a,b,j)*
      Math.min(join*3,1)*Math.sin(Math.PI*v);
  };
  const segments=k.high?18:9, positions=[], uv=[], indices=[];
  for(let j=0;j<=segments;j++)for(let i=0;i<=segments;i++){
    const u=i/segments,v=j/segments;
    const x=(u*2-1)*half,z=(v*2-1)*side;
    positions.push(x,fabricHeight(u,v),z);uv.push(u,1-v);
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
  k.box(2*half,.039,2*side,0,.020,0,'bedBacking',0);
  for(const z of [-side+.011,side-.011])k.box(2*half,.021,.022,0,.037,z,'hem',0);
  k.box(.024,.027,side*1.98,-sign*(half-.012),.046,0,'hem',0);
  const count=k.high?31:13;
  for(let j=0;j<count;j++){
    const x=-half+.065+j/(count-1)*(2*half-.13);
    for(const z of [-side+.018,side-.018])k.beam([x-.006,.047,z],[x+.006,.048,z+.004],.0025,'stitch',.0021,6);
  }
  for(const z of [-side/3,side/3]){
    // The stitch line ends before the join. Continuous fabric height is shared.
    const segments=k.high?15:7;
    for(let i=0;i<segments;i++){
      const u=(i+.4)/segments, x=(2*u-1)*half*.88;
      const h=fabricHeight((x+half)/(2*half),(z/side+1)/2)+.001;
      k.beam([x-.008,h,z],[x+.008,h,z+.002],.0019,'stitch',.0018,k.high?8:6);
    }
  }
}

function prism(k,ringSpecs,role,{capTop=true,inward=false,topRole=role}={}){
  const sides=ringSpecs[0][2].length, data=[],uv=[],topData=[],topUV=[];
  const rings=ringSpecs.map(([y,scale,polygon,x=0,z=0])=>polygon.map(([u,v])=>[x+u*scale,y,z+v*scale]));
  const low=ringSpecs[0][0],height=ringSpecs.at(-1)[0]-low;
  const spanX=Math.max(.001,...ringSpecs.flatMap(([,s,p])=>p.map(([x])=>Math.abs(s*x))));
  const spanZ=Math.max(.001,...ringSpecs.flatMap(([,s,p])=>p.map(([,z])=>Math.abs(s*z))));
  const triangle=(corners,positions=data,coords=uv)=>{
    for(const [v,u,w] of inward?[corners[0],corners[2],corners[1]]:corners){positions.push(...v);coords.push(u,w);}
  };
  const sideUV=(point,u)=>[point,u,1-(point[1]-low)/height];
  for(let row=0;row<rings.length-1;row++)for(let i=0;i<sides;i++){
    const n=(i+1)%sides,a=rings[row][i],b=rings[row][n],c=rings[row+1][i],d=rings[row+1][n];
    const left=i/sides,right=(i+1)/sides;
    triangle([sideUV(a,left),sideUV(c,left),sideUV(b,right)]);
    triangle([sideUV(b,right),sideUV(c,left),sideUV(d,right)]);
  }
  const cap=(ring,vertex)=>{
    const [x,y,z]=vertex,[,,,cx=0,cz=0]=ring;
    return [vertex,.5+(x-cx)/(2*spanX),.5+(z-cz)/(2*spanZ)];
  };
  for(let n=1;n<sides-1;n++){
    if(!inward)triangle([rings[0][0],rings[0][n],rings[0][n+1]].map(point=>cap(ringSpecs[0],point)));
    if(capTop){
      const top=[rings.at(-1)[0],rings.at(-1)[n+1],rings.at(-1)[n]].map(point=>cap(ringSpecs.at(-1),point));
      if(topRole===role)triangle(top);
      else triangle(top,topData,topUV);
    }
  }
  for(const [name,position,coordinates] of [[role,data,uv],[topRole,topData,topUV]]){
    if(!position.length)continue;
    const geo=new THREE.BufferGeometry();
    geo.setAttribute('position',new THREE.Float32BufferAttribute(position,3));
    geo.setAttribute('uv',new THREE.Float32BufferAttribute(coordinates,2));
    geo.computeVertexNormals();
    k.put(geo,name);
  }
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

function skullMeshes(k, dims, rotate, move, role='ivory', detail=k.high, scale=1){
  const {vaultRadii,vaultCenter}=dims;
  const point=(p)=>new THREE.Vector3(...p).multiplyScalar(scale).applyQuaternion(rotate).add(new THREE.Vector3(...move)).toArray();
  const oval=(p,extent,mat=role)=>{
    const g=new THREE.SphereGeometry(1,detail?24:12,detail?20:12).toNonIndexed();
    g.scale(...extent.map(n=>n*scale));
    k.put(g,mat,point(p),rotate);
  };
  const arch=(p,r,mat=role)=>k.rod(p.map(point),r*scale,mat);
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
  const head=new THREE.Vector3(...a), tip=new THREE.Vector3(...b);
  const axis=tip.clone().sub(head);
  const len=axis.length();
  const q=new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),axis.normalize());
  const span=Math.min(.14,cap/Math.max(len,.001));
  const sections=[
    [-span,.07,0],[-span*.65,1.06,0],[0,1.22,.04],[.08,1.01,.1],[.17,.72,.22],
    [.30,.69,.44],[.52,.72,.57],[.70,.79,.40],[.83,.87,.18],[.933,1.07,.08],
    [1,1.29,0],[1+span*.64,1.04,-.04],[1+span,.07,0]
  ];
  const n=k.high?24:12, positions=[],uv=[];
  const section=sections.map(([t,f,bow],j)=>Array.from({length:n},(_,i)=>{
    const theta=tau*i/n, neck=1+.065*Math.cos(3*theta+j*.54)+.033*Math.cos(2*theta-j*.42);
    const r=(j<=2||j>=10?cap:radius)*f*neck;
    return [Math.cos(theta)*r+bow*radius*.42,t*len,Math.sin(theta)*r*(.76+.14*Math.sin(t*Math.PI))];
  }));
  const tri=(u,v,w)=>{
    for(const [row,i] of [u,v,w]){
      positions.push(...section[row][i%n]);uv.push(i/n,row/(section.length-1));
    }
  };
  for(let row=0;row<section.length-1;row++)for(let i=0;i<n;i++){
    tri([row,i],[row+1,i],[row,i+1]);tri([row,i+1],[row+1,i],[row+1,i+1]);
  }
  for(let i=1;i<n-1;i++){
    tri([0,0],[0,i],[0,i+1]);
    const end=section.length-1;
    tri([end,0],[end,i+1],[end,i]);
  }
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  geometry.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  geometry.computeVertexNormals();
  k.put(geometry,role,a,q);
  for(const side of [-1,1]){
    const condyle=new THREE.SphereGeometry(1,k.high?16:8,k.high?12:8).toNonIndexed();
    condyle.scale(cap*.54,cap*.73,cap*.65);
    const position=new THREE.Vector3(side*cap*.49,len-cap*.11,cap*.05).applyQuaternion(q).add(head);
    k.put(condyle,role,position.toArray(),q);
  }
}

function bonework(k,item){
  const p=item.profile, d=item.shapePlan.dimensions,n=item.phase;
  const mass=item.hdBoneFullness??1;
  const quarter=item.axes[0]==='x'?1:0;
  k.move(quarter);
  const tube=(points,radius,role)=>{
    const spline=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...p)));
    k.put(new THREE.TubeGeometry(spline,24,radius,k.high?16:8,false).toNonIndexed(),role);
  };
  if(item.partGuide){
    k.move(0);
    for(const {pointsM,shaftRadius:r} of item.partGuide){
      const [a,m,b]=pointsM;
      if(p==='bone shards'){
        tube([a,m,b],r*mass,'bone');
        k.ball(...a,r*.72,r*.77,r*.67,'boneBreak',false,true);
        k.ball(...b,r*.81,r*.87,r*.77,'bone',false,true);
      }else{
        longBone(k,a,b,r*mass,r*1.14);
      }
    }
    return;
  }
  if(item.hdBoneParts){
    k.move(0);
    for(const {kind,center,size,angle} of item.hdBoneParts){
      const horizontal=new THREE.Vector3(Math.cos(angle)+Math.sin(angle),0,
        Math.sin(angle)-Math.cos(angle)).normalize();
      const perpendicular=new THREE.Vector3(-horizontal.z,0,horizontal.x);
      const base=new THREE.Vector3(...center);
      const point=(long,wide=0,dy=0)=>base.clone()
        .addScaledVector(horizontal,long*size).addScaledVector(perpendicular,wide*size).add(new THREE.Vector3(0,dy,0)).toArray();
      if(kind==='bone'){
        longBone(k,point(-.46,0,-.004),point(.43,.014,.003),size*.079,size*.121);
      }else if(kind==='rib'){
        tube([point(-.48,-.08),point(-.22,.13,.017),point(.13,.19,.022),point(.49,-.06)],size*.077,'bone');
      }else if(kind==='cage'){
        for(let j=0;j<5;j++){
          const a=(j-2)*.18,b=.40+.07*Math.sin(j*Math.PI/4);
          tube([point(a,-b,-.053),point(a,-b*.76,.028),point(a,0,.082),
            point(a,b*.72,.058),point(a,b,.015)],size*.038,'bone');
        }
        tube([point(-.49,.34,.016),point(0,.41,.024),point(.49,.34,.014)],size*.044,'bone');
      }else if(kind==='skull'){
        const q=new THREE.Quaternion().setFromEuler(new THREE.Euler(-.59,.71+Math.sin(angle)*.18,angle*.18,'YXZ'));
        skullMeshes(k,{vaultCenter:[0,.038,-.023],vaultRadii:[.116,.125,.103],orbitRadii:[.049,.041]},
          q,point(0,0,.004),'bone',k.high,size*3.6);
      }else if(kind==='spine'){
        for(let j=0;j<8;j++){
          const t=j/7-.5;
          const center=point(t,.11*Math.cos(t*5),.014*Math.cos(t*3));
          k.ball(...center,size*.091,size*.063,size*.085,'bone',false,true);
          for(const side of [-1,1])
            k.beam(center,point(t-.035,.11*Math.cos(t*5)+side*.17,.011),size*.025,'bone',size*.017,k.high?9:6);
        }
      }else{
        for(const side of [-1,1]){
          k.ball(...point(-.22,side*.25,.015),size*.176,size*.110,size*.122,'bone',false,true);
          tube([point(-.38,side*.18),point(-.20,side*.37,.016),point(.25,side*.22,-.009),
            point(.46,0,-.012),point(.03,side*.085),point(-.38,side*.18)],size*.056,'bone');
        }
      }
    }
    return;
  }
  const ribCage=(x,y,z)=>{
    for(let j=0;j<5;j++){
      const z1=z+(j-2)*.054,w=(.087+.028*Math.sin(j*Math.PI/5))*mass;
      tube([[x-w*.67,y+.01,z1],[x-w,y+.073,z1-.006],[x,y+.128*mass,z1],
        [x+w,y+.075,z1+.011],[x+w*.62,y+.023,z1]],d.ribRadius*mass,'bone');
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
      k.ball(.042,.070,-.206,.068,.068,.060,'bone');
      k.ball(.045,.041,-.155,.043,.035,.036,'bone');
      for(const side of [-1,1]){
        k.ball(.045+side*.026,.052,-.126,.013,.016,.012,'shadow');
        tube([[.045+side*.030,.044,-.160],[.045+side*.028,.028,-.125],[.045,.028,-.116]],.008,'bone');
      }
      for(const sign of [-1,1])longBone(k,[sign*.141,.037,-.112],[sign*.161,.042,.173],.015,.022);
      tube([[-.09,.031,.104],[0,.067,.167],[.09,.031,.113]],.020,'bone');
    }
    return;
  }
  if(p.includes('skeleton')&&item.spriteHeightPx>50){
    const hand=quarter?-1:1;
    const q=new THREE.Quaternion().setFromEuler(new THREE.Euler(-.18,quarter?-.70:.67,hand*.22,'YXZ'));
    const dims={vaultCenter:[0,.029,-.015],vaultRadii:[.119,.129,.112],orbitRadii:[.050,.044]};
    skullMeshes(k,dims,q,[0,1.292,.03],'bone',k.high,.67);
    longBone(k,[0,.77,0],[0,1.245,0],.026,.032);
    for(let link=0;link<6;link++){
      const path=Array.from({length:14},(_,i)=>{
        const a=i*tau/14, x=Math.cos(a)*.018;
        return new THREE.Vector3(hand*(.071+link*.002)+(link%2?0:x),1.67-link*.036+Math.sin(a)*.029,
          -.012+(link%2?x:0));
      });
      k.put(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(path,true),k.high?24:14,.007,k.high?10:6,true).toNonIndexed(),'iron');
    }
    tube([[0,1.10,.144],[.006,1.055,.156],[.005,1.004,.161],[.012,.965,.142]],.017,'bone');
    for(const d of [-1,1]){
      tube([[d*.039,.798,-.006],[d*.104,.751,.023],[d*.112,.697,.063],[d*.055,.682,.091],[0,.718,.104]],.022,'bone');
      longBone(k,[d*.094,d===1?.298:.241,.049],[d*.130,d===1?.269:.205,.114],.013,.017);
      for(const t of (k.high?[0,1,2]:[0,2]))
        k.beam([d*.129+t*.009,d===1?.270:.206,.108],[d*.137+t*.009,d===1?.268:.204,.145],.004,'bone',.003,7);
    }
    for(const side of [-1,1]){
      const knee=side===1?(quarter?[.17,.64,.257]:[.116,.66,.322]):[-.105,.51,-.053];
      const ankle=side===1?[.077,.338,.071]:[-.132,.235,.048];
      longBone(k,[side*.061,.79,0],knee,.024,.032);
      longBone(k,knee,ankle,.021,.030);
      if(side===hand){
        longBone(k,[hand*.133,1.13,0],[hand*.214,1.268,-.035],.022,.026);
        longBone(k,[hand*.214,1.268,-.035],[hand*.087,1.485,-.009],.016,.022);
        k.ball(hand*.087,1.482,-.009,.023,.030,.019,'bone');
        for(let strap=0;strap<4;strap++){
          const t=.26+strap*.13;
          const p=knee.map((a,i)=>THREE.MathUtils.lerp(ankle[i],a,t));
          const u=knee.map((a,i)=>THREE.MathUtils.lerp(ankle[i],a,t+.043));
          k.beam(p,u,.028,'remnantLeather',.027,k.high?12:8);
        }
      }else{
        longBone(k,[side*.132,1.13,0],[side*.173,.953,.033],.021,.029);
        longBone(k,[side*.173,.953,.033],[side*.102,.82,.093],.017,.023);
      }
      if(p.includes('meat')||side===1){
        const x=side===1?.077:-.132;
        const y=side===1?.338:.235;
        const z=side===1?.071:.048;
        k.ball(x,y-.046,z+.054,.034,.033,.083,'remnantLeather',false,true);
      }
      for(let j=0;j<5;j++){
        const y=.88+j*.049;
        tube([[0,y,.005],[side*.109,y+.033,.018],[side*.133,y-.016,.084],[side*.047,y-.038,.150]],.013,'bone');
      }
    }
    if(p.includes('meat')){
      for(const sign of [-1,1]){
        const edge=.140*sign;
        solidSection(k,[[edge,1.135],[edge+sign*.046,1.091],[edge+sign*.019,.982],
          [edge-sign*.010,1.027],[edge-sign*.030,.932],[edge-sign*.060,1.068]],.013,'redRemnant',[0,0,.073]);
        solidSection(k,[[edge*.54,.778],[edge*.89,.745],[edge*.66,.641],[edge*.45,.678],
          [edge*.33,.628],[edge*.19,.754]],.018,'redRemnant',[0,0,.088]);
      }
    }
    return;
  }
  if(p==='rib cage'){ribCage(0,.022,0);return;}
  if(p==='jaw bone'){
    tube([[-.100,.095,-.074],[-.108,.052,.014],[-.074,.041,.076],[0,.034,.108],
      [.074,.041,.076],[.108,.052,.014],[.100,.095,-.074]],.019*mass,'bone');
    for(const s of [-1,1]){
      k.ball(s*.100,.099,-.075,.023,.014,.018,'bone',false,true);
      for(let i=0;i<5;i++){
        const x=s*(.021+i*.014);
        const z=.113-.009*i;
        k.box(.010,.012+i*.001,.014,x,.058+i*.002,z,'ivory',k.high?.0018:0);
      }
    }
    return;
  }
  if(p==='pelvis bone'){
    for(const side of [-1,1]){
      const x=side*.075;
      k.ball(x,.080,-.051,.065,.041,.047,'bone',false,true);
      tube([[x,.088,-.062],[x+side*.029,.060,-.008],[x+side*.013,.035,.070],
        [side*.026,.033,.111],[0,.057,.064],[side*.039,.069,.024],[x,.088,-.062]],.016*mass,'bone');
      k.ball(side*.113,.064,.028,.025,.025,.029,'bone',false,true);
    }
    solidSection(k,[[-.049,.042],[.050,.040],[.041,.085],[0,.108],[-.043,.087]],.027,'bone',[0,0,-.057]);
    return;
  }
  if(p==='spine'){
    const path=t=>[.048*mass*Math.sin(t*Math.PI*1.35)-.025,.039+.021*Math.sin(t*Math.PI),-.17+t*.34];
    tube(Array.from({length:8},(_,i)=>path(i/7)),.014,'bone');
    for(let j=0;j<8;j++){
      const [x,y,z]=path(j/7);
      k.ball(x,y,z,.023,.020,.015,'bone',false,true);
      k.beam([x,y+.006,z],[x-.009,y+.026,z-.008],.006,'bone',.004,k.high?8:6);
      for(const side of [-1,1])k.beam([x+side*.012,y+.001,z],[x+side*.029,y+.012,z+.005],.005,'bone',.003,6);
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
    for(let j=0;j<3;j++){
      const x=(j-1)*.106,z=-.047+(j%2)*.060,w=.013+j*.003;
      const shard=[[-w,-w],[w,-w*.6],[w*.84,w*.49],[w*.14,w],[-w*.89,w*.42]];
      const g=new THREE.Quaternion().setFromEuler(new THREE.Euler(j%2?1.35:1.59,0,.17*j));
      const vertices=[];
      for(const [y,r] of [[0,1],[.042,.91],[.088,.74]])for(const [u,v] of shard){
        vertices.push(new THREE.Vector3(u*r,y+(v/w)*.005,v*r).applyQuaternion(g).add(new THREE.Vector3(x,.026,z)).toArray());
      }
      const triangle=[];
      for(let row=0;row<2;row++)for(let i=0;i<5;i++){
        const n=(i+1)%5;
        triangle.push(vertices[row*5+i],vertices[(row+1)*5+i],vertices[row*5+n],vertices[row*5+n],vertices[(row+1)*5+i],vertices[(row+1)*5+n]);
      }
      const m=new THREE.BufferGeometry();
      m.setAttribute('position',new THREE.Float32BufferAttribute(triangle.flat(),3));
      m.setAttribute('uv',new THREE.Float32BufferAttribute(triangle.flatMap(([x,y,z])=>[.5+z*5,.5+y*8]),2));
      m.computeVertexNormals();
      k.put(m,'bone');
      k.ball(x+.004,.033,z+.074,.009,.008,.008,'boneBreak',false,true);
      if(k.high)k.ball(x-.004,.038,z+.070,.005,.004,.006,'ivory',false,true);
    }
    return;
  }
  longBone(k,[0,.036,-.19],[.018,.051,.175],d.shaftRadius*mass,d.distalRadius*mass);
}

function sign(k,item){
  k.move(item.axes[0]==='x'?0:1);
  const w=.64,h=.505,y=.29;
  for(let j=0;j<3;j++){
    k.box(w-(j%2)*.009,h/3-.002,.059,0,y+(j-1)*h/3,0,'timber',.008);
  }
  for(const x of [-.183,.183])k.box(.063,.445,.037,x,y,-.041,'spindleWood',.006);
  const face=new THREE.PlaneGeometry(w-.009,h-.014,k.high?8:1,k.high?4:1).toNonIndexed();
  k.put(face,'letteredWood',[0,y,.031]);
  for(const x of [-.26,.26])for(const y1 of [.125,.453])
    k.ball(x,y1,.032,.009,.009,.006,'hinge',true,true);
}

function octagon(x,z,cut=.20){
  return [[-x+cut*x,-z],[x-cut*x,-z],[x,-z+cut*z],[x,z-cut*z],
    [x-cut*x,z],[-x+cut*x,z],[-x,z-cut*z],[-x,-z+cut*z]];
}

function pedestal(k,item){
  const h=item.height||1.008;
  const base=octagon(.166,.154,.13),shaft=octagon(.108,.096,.24),cap=octagon(.185,.173,.13);
  prism(k,[[0,.91,base],[.021,1,base],[.106,1,base],[.123,.91,base]],'stoneFoot');
  prism(k,[[.123,.91,base],[.147,.90,base],[.157,.79,base],[.222,.79,base],[.235,.68,base]],'rimstone');
  prism(k,[[.232,1.12,shaft],[.252,1.16,shaft],[.274,1.08,shaft],[.315,1.03,shaft],
    [h-.278,.92,shaft],[h-.250,1.02,shaft]],'skin');
  prism(k,[[h-.252,.79,cap],[h-.232,.83,cap],[h-.208,1.03,cap],[h-.156,1.03,cap],
    [h-.141,.89,cap],[h-.102,.89,cap],[h-.089,1.03,cap],[h-.026,1.03,cap],[h,.94,cap]],'rimstone',{topRole:'stoneCrown'});
  for(let side=0;side<4;side++){
    k.move(side);
    for(const x of [-.073,.073])
      k.box(.024,h-.55,.019,x,h*.51,.096,'stoneFoot',k.high?.007:0);
    for(const y of [.29,h-.285])k.box(.17,.023,.019,0,y,.096,'relief',.005);
    if(k.high)k.box(.101,.027,.013,0,.319,.097,'relief',.005);
  }
}

function brazier(k){
  const r=.29;
  revolve(k,[[0,.018],[.18,.018],[.233,.042],[.266,.078],[r,.112],[r,.148],
    [r-.020,.151],[r-.024,.126],[.218,.067],[.131,.043],[0,.043]],'burntIron');
  revolve(k,[[.279,.133],[.296,.133],[.298,.148],[.292,.155],[.278,.154],[.279,.133]],'iron');
  revolve(k,[[.132,0],[.183,0],[.187,.011],[.182,.021],[.136,.021],[.132,0]],'burntIron');
  const grate=new THREE.CylinderGeometry(.239,.209,.016,k.high?32:16).toNonIndexed();
  k.put(grate,'emberVein',[0,.074,0]);
  for(let j=0;j<27;j++){
    const angle=j*2.39996;
    const rad=j===0?0:Math.sqrt(j/27)*.224;
    const x=Math.cos(angle)*rad,z=Math.sin(angle)*rad;
    const size=.025+k.random(j+18)*.022,h=.018+k.random(j+32)*.027;
    const xz=octagon(size,size*(.64+k.random(j+4)*.3),.46);
    prism(k,[[.077,.71,xz,x,z],[.093,1.04,xz,x,z],[.095+h,.94,xz,x+.006,z-.004],
      [.105+h,.66,xz,x-.008,z+.006]],j%5===1?'ashCoal':'coal');
    if(j%3===0||k.high&&j%4===1){
      const y=.105+h;
      const mid=[x-.006,y+.0008,z+.005];
      const start=[x+size*.47,y-h*.32,z-size*.43],end=[x-size*.48,y-h*.32,z+size*.30];
      k.beam(start,mid,.0032,'emberVein',.003,6);
      k.beam(mid,end,.003,'emberVein',.0021,6);
    }
    if(j<8){
      const y=.104+h;
      const a=angle+.75;
      const center=[x+Math.cos(a)*size*.34,y+.002,z+Math.sin(a)*size*.34];
      k.beam([x+Math.cos(a-.62)*size*.53,y-.011,z+Math.sin(a-.62)*size*.53],center,.0046,'emberHot',.0034,6);
      k.beam(center,[x+Math.cos(a+.57)*size*.56,y-.013,z+Math.sin(a+.57)*size*.56],.0036,'emberHot',.0031,6);
    }
    if(j%2===0){
      const a=angle+.75;
      k.beam([x+Math.cos(a)*size*.63,.100,z+Math.sin(a)*size*.63],
        [x+Math.cos(a)*size*1.07,.094,z+Math.sin(a)*size*1.07],.0044,'emberVein',.0032,6);
    }
  }
  // Split embers expose hot fracture faces above the ash bed.
  for(const [x,z,width,height] of [[-.079,.020,.034,.040],[.042,.078,.028,.034],
    [.097,-.012,.029,.036],[-.028,-.091,.028,.036]]){
    const partlyCracked=octagon(width,.019,.42);
    prism(k,[[.104,.73,partlyCracked,x,z],[.104+height,1,partlyCracked,x+.004,z],
      [.111+height,.66,partlyCracked,x+.005,z-.003]],'emberHot');
    const chars=octagon(width*.92,.016,.48);
    prism(k,[[.109+height,1,chars,x+.005,z],[.117+height,.88,chars,x+.007,z-.003]],'coal');
  }
}

function tools(k,item){
  const bag=Array.from({length:16},(_,i)=>{
    const a=i*tau/16;
    return [.166*Math.cos(a)*(1+.06*Math.sin(a*3)),.122*Math.sin(a)*(1-.07*Math.cos(a*3))];
  });
  const liner=bag.map(([x,z])=>[x*.81,z*.78]);
  prism(k,[[0,.65,bag],[.029,.87,bag],[.086,1.03,bag],[.148,1,bag],
    [.257,.83,bag],[.282,.90,bag],[.305,.97,bag]],'hideBag',{capTop:false});
  // Open mouth: dark interior is lower than the rolled leather lip.
  prism(k,[[.232,.94,liner],[.249,1.01,liner],[.294,1.12,liner]],'bagInterior',{capTop:false,inward:true});
  prism(k,[[.222,.94,liner],[.252,1.01,liner]],'bagInterior');
  const closed=[...bag,bag[0]].map(([x,z])=>[x*.985,.310,z*.985]);
  k.rod(closed,.012,'bagTrim');
  for(const s of [-1,1]){
    const x=s*.089;
    k.rod([[x,.258,-.086],[x,.245,-.143],[x,.117,-.172],[x,.065,-.103]],.011,'bagTrim');
    k.box(.024,.173,.018,x,.183,.110,'bagTrim',.005);
    for(const y of [.147,.185])k.box(.040,.007,.009,x,y,.126,'brass',.002);
    for(const edge of [-1,1])k.box(.007,.042,.009,x+edge*.017,.166,.126,'brass',.002);
    k.box(.007,.025,.008,x,.166,.129,'brass',.002);
    if(k.high)for(let j=0;j<12;j++){
      const y=.068+j*.017;
      k.beam([s*.127,y,.087],[s*.123,y+.006,.090],.0028,'stitch',.0022,6);
    }
  }
  k.ball(-.115,.084,.044,.058,.060,.047,'hideBag');
  k.box(.061,.088,.023,.104,.125,.107,'hideBag',.009);
  k.box(.039,.022,.012,.107,.137,.123,'iron',.005);
  // Short, broad bag and a denser vertical bundle match the sprite's two main masses.
  for(const part of Object.values(k.parts))for(let i=0;i<part.position.length;i+=3){
    part.position[i+1]*=.88;
    const length=Math.hypot(part.normal[i],part.normal[i+1]/.88,part.normal[i+2]);
    if(length){
      part.normal[i]/=length;part.normal[i+1]/=.88*length;part.normal[i+2]/=length;
    }
  }
  for(let j=0;j<11;j++){
    const x=(j%6-2.5)*.033,z=(j<6?-.039:.034)+(j%2)*.019;
    const tip=[x*1.48,.481+k.random(j+10)*.088,z+.014];
    k.beam([x*.69,.176,z],tip,.0085,'spindleWood',.0062,k.high?10:6);
    const f=tip[1];
    const feather=[[-.004,f-.100],[-.035,f-.058],[-.025,f-.024],[.006,f-.015],[.009,f-.092]];
    const profile=feather.map(([dx,y])=>[tip[0]+dx*.83,y]);
    solidSection(k,profile,.006,j%3?'feather':'featherShade',[0,0,z+.015]);
    if(k.high){
      const vane=new THREE.Shape(feather.map(([dx,y])=>new THREE.Vector2(dx*.76,y)));
      const blade=new THREE.ExtrudeGeometry(vane,{depth:.0032,bevelEnabled:false});
      blade.rotateY(Math.PI/2);
      k.put(blade,'featherShade',[tip[0],0,z+.014]);
    }
    if(k.high)k.beam([tip[0]-.009,f-.080,z+.018],[tip[0]-.015,f-.031,z+.018],.0021,'featherShade',.0018,6);
    k.box(.009,.016,.008,tip[0],f+.002,z+.015,'spindleWood',.001);
  }
}

const forms={scroll,bedroll,crystal,skull,sign,pedestal,brazier,tools,bonework};
export function shape(kit,item,{canonical=false}={}){ forms[item.form](kit,item,canonical); }
