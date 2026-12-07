import * as THREE from 'three';
import { lathe } from '../orthographic-0652-0a5f/furniture.mjs';

const tau=2*Math.PI;
const clamp=THREE.MathUtils.clamp;
const mix=THREE.MathUtils.lerp;
const frac=n=>n-Math.floor(n);

function leaves(k,points){
  if(!points.length)return;
  const xyz=[],uv=[];
  for(const {x,y,z,w,l,a,tilt} of points){
    const c=Math.cos(a),s=Math.sin(a),rise=Math.sin(tilt)*l,reach=Math.cos(tilt)*l;
    const base=[x,y,z],nose=[x+c*reach,y+rise,z+s*reach],spine=[x+c*reach*.49,y+rise*.51+w*.21,z+s*reach*.49];
    const edge=l*.50*Math.cos(tilt);
    const left=[x+c*edge-s*w,y+rise*.39,z+s*edge+c*w],right=[x+c*edge+s*w,y+rise*.39,z+s*edge-c*w];
    for(const [p,u,v] of [[base,0,.5],[left,.49,0],[spine,.49,.5],[spine,.49,.5],[left,.49,0],[nose,1,.5],
      [base,0,.5],[spine,.49,.5],[right,.49,1],[spine,.49,.5],[nose,1,.5],[right,.49,1]]){
      xyz.push(...p);uv.push(u,v);
    }
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(xyz,3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  g.computeVertexNormals();
  k.put(g,'leaf');
}

const narrowRole=(kind,y)=>kind==='cotton'?'linen':kind==='wheat'||kind==='cattails'||kind==='pampas grass'?'straw':y?'leaf':'leaf';
const group=(k,cx,cy,cz,rx,ry,rz,seed,amount=18)=>{
  const out=[];
  for(let i=0;i<amount;i++){
    const a=i*2.399+seed,v=(k.random(i*7+seed*27)-.5)*2,t=Math.sqrt(1-v*v);
    const x=cx+rx*t*Math.cos(a), y=cy+ry*v,z=cz+rz*t*Math.sin(a);
    out.push({x,y,z,l:.13+rx*.23*k.random(i+91),w:.038+rx*.07*k.random(i+13),a:a+.41,
      tilt:(k.random(i+39)-.50)*1.55});
  }
  return out;
};

function canopy(k,item){
  const {ball,beam,rod,random,high}=k;
  const segment=item.profile.endsWith('Sliver');
  const foliage=item.profile.startsWith('crown');
  const spruce=item.profile==='conifer';
  const h=clamp(item.spriteHeightPx*.033,.56,5.32);
  const spread=clamp(item.widthPx*.026,.10,2.24);
  const w=spread*.55;
  const pale=item.kind==='holiday'?'ornament':'foliage';
  if(segment){
    const bands=item.bands??Array.from({length:8},()=>[.14,.52,.88]);
    const points=bands.map(([l,m,r],i)=>[(m-.5)*spread,h*(1-(i+.5)/8),(random(i)-.5)*.095]);
    if(foliage){
      // The edge facing adjacent Graphic slots stays close to the tile cut plane.
      const leaflets=[];
      for(let j=0;j<bands.length;j++){
        const [l,m,r]=bands[j],row=points[j],width=(r-l)*spread;
        if(width<spread*.022)continue;
        const radius=Math.max(.028,width*.61);
        ball(row[0],row[1],row[2],radius,h*.103,Math.max(.09,radius*.59),'foliage',true);
        leaflets.push(...group(k,...row,radius,h*.098,radius*.57,j,high?15:5));
      }
      leaves(k,leaflets);
    }else{
      for(let j=0;j<points.length-1;j++){
        const [l,,r]=bands[j];
        if(r-l<.02&&j>0&&j<7)continue;
        const width=clamp((r-l)*spread*.28,.012,.113);
        beam(points[j],points[j+1],width,'skin',width*(1.02+j*.036),high?8:5);
        if(high&&r-l>.14){
          const p=points[j],tip=points[j+1];
          beam(p,[p[0]+(j%2?-.55:.50)*(r-l)*spread,tip[1]+h*.12,p[2]+(.5-random(j+5))*.21],
            Math.max(.01,width*.37),'skin',.004,6);
        }
      }
    }
    return;
  }
  const height=foliage?h*.79:h;
  const trunkH=spruce?.79:.80,root=Math.min(.26,w*.238);
  const growth=([x,y,z])=>[x,h*y,z];
  const trunk=[growth([0,0,0]),growth([w*.08,.30,-w*.035]),growth([-w*.056,.55,w*.046]),growth([w*.156,trunkH,0])];
  const removeTrunk=foliage||item.kind==='cedar needles'||item.kind==='cypress leaves';
  if(!removeTrunk){
    for(let i=0;i<3;i++)beam(trunk[i],trunk[i+1],root*(1-i*.23),'bark',root*(.80-i*.23),high?11:7);
    for(let i=0;i<(high?6:3);i++){
      const a=i*tau/(high?6:3);
      beam([0,.09,0],[Math.sin(a)*root*2.4,.008,Math.cos(a)*root*2.4],root*.48,'bark',.012,high?8:5);
    }
  }
  const detail=[];
  if(spruce){
    const rounds=h>3?8:6;
    for(let j=0;j<rounds;j++){
      const f=j/(rounds-1), y=h*(.29+.61*f), r=w*(.98-.80*f);
      for(let i=0;i<5;i++){
        const a=tau*i/5+f*3.23,c=Math.cos(a),s=Math.sin(a);
        if(!removeTrunk)beam([0,y,0],[c*r,y-h*.062,s*r],root*.11,'bark',.009,high?8:5);
        const part=[c*r*.68,y-.02,s*r*.68];
        ball(...part,r*.47,h*.096,r*.49,'foliage',true);
        detail.push(...group(k,...part,r*.54,h*.090,r*.52,i+10*j,high?8:3));
        if(item.kind==='holiday'&&(j+i)%2===0)ball(c*r*.96,y-h*.028,s*r*.96,.046,.047,.044,['red','bronze','blue'][i%3],true);
      }
    }
  }else{
    const rounds=item.dry?(high?10:8):7;
    for(let i=0;i<rounds;i++){
      const a=i*2.399+random(i)*.42,r=w*(.63+random(i+6)*.37);
      const y=h*(.32+.15*random(i+41)),top=h*(.59+.19*random(i+21));
      const x=Math.sin(a)*r,z=Math.cos(a)*r*.72;
      const branch=[[0,y,0],[x*.42,mix(y,top,.51),z*.59],[x,top,z]];
      if(!removeTrunk){
        const thick=root*(.26+.20*random(i));
        beam(branch[0],branch[1],thick,'bark',thick*.62,high?9:6);
        beam(branch[1],branch[2],thick*.63,'bark',thick*.36,high?8:5);
        for(let j=0;j<(high?3:2);j++){
          const sub=a+(j-1)*.67;
          beam(branch[j===0?1:2],[x*.85+Math.sin(sub)*w*.38,top+h*(.08+.078*random(j+i*6)),z*.80+Math.cos(sub)*w*.29],
            thick*.35,'bark',.008,high?7:4);
        }
      }
      if(!item.dry){
        const p=[x*.67,foliage?top*.70:top,z*.78],size=(.42+random(i+27)*.22)*w;
        const coreHeight=Math.max(.142,height*.125);
        ball(p[0],p[1]-.039,p[2],size*.80,coreHeight,size*.72,'foliage',true);
        for(let j=0;j<(high?5:3);j++){
          const angle=(j+1)*2.399+a, small=size*(.40+.16*random(i*6+j));
          const x0=p[0]+Math.cos(angle)*size*.49,y0=p[1]+(random(j*11+i)-.35)*coreHeight,z0=p[2]+Math.sin(angle)*size*.48;
          ball(x0,y0,z0,small,small*.72,small*.91,'foliage',true);
        }
        detail.push(...group(k,...p,size,height*.163,size*.92,i,high?27:7));
        if(/apple|peach|pear|walnut/.test(item.kind)){
          for(let j=0;j<(high?4:2);j++){
            const th=j*2.4+a;ball(p[0]+Math.sin(th)*size*.81,p[1]-.031-random(i+5)*.27,p[2]+Math.cos(th)*size*.76,
              .051,.052,.048,'fruit',true);
          }
        }
      }
    }
    if(!item.dry){
      const center=[w*.06,foliage?h*.63:h*.78,0],size=w*.62;
      ball(...center,size*.87,h*.156,size*.79,'foliage',true);
      detail.push(...group(k,...center,size,h*.178,size*.90,19,high?32:8));
    }
  }
  if(!item.dry)leaves(k,detail);
}

function fronds(k,item){
  const {beam,ball,rod,random,high}=k;
  const h=clamp(item.spriteHeightPx*.036,.48,3.97),w=clamp(item.widthPx*.025,.22,1.23);
  const h0=item.profile==='palm'?h*.72:h*.07;
  const trunk=item.profile==='palm'&&!['elephant ear plant','fan plant'].includes(item.kind);
  if(trunk){
    const r=clamp(w*.097,.043,.135),n=high?9:6;
    for(let i=0;i<n;i++){const t=i/n;beam([w*t*.18,h0*t,0],[w*(i+1)/n*.18,h0*(i+1)/n,0],r*(1-.49*t),'bark',r*(.98-.49*t),high?10:6);}
  }
  const out=[],branches=high?10:7;
  for(let j=0;j<branches;j++){
    const a=j*2.399,c=Math.cos(a),s=Math.sin(a);
    const reach=w*(.65+.28*random(j)),rise=h*(trunk?.16:.42)*(.42+.60*random(j+3));
    const dx=trunk?w*.172:0;
    const path=[[dx,h0,0],[dx+c*reach*.44,h0+rise,s*reach*.44],[dx+c*reach,h0+rise*.29,s*reach]];
    rod(path,high?.013:.020,'stem');
    if(['elephant ear plant','large fern','banana tree','small banana tree'].includes(item.kind)){
      out.push({x:dx+c*reach*.32,y:h0+rise*.66,z:s*reach*.32,w:w*.19,l:reach*.69,a,tilt:-.17});
    }else for(let i=0;i<(high?8:5);i++){
      const t=.19+i*(high?.097:.16),span=reach*(.35-.18*t);
      for(const side of [-1,1]){
        out.push({x:dx+c*reach*t,y:h0+rise*Math.sin(t*Math.PI)*.86,z:s*reach*t,
          w:span*.24,l:span,a:a+side*(1.05-.48*t),tilt:-.25+random(j+i)*.5});
      }
    }
  }
  if(item.kind==='coconut palm'||item.kind==='date palm'){
    for(const x of [-.069,.06,.15])ball(x+w*.15,h0-.059,.012,.058,.056,.047,'fruit',true);
  }
  leaves(k,out);
}

function vegetation(k,item){
  const {ball,beam,rod,random,high}=k;
  const name=item.kind,form=item.profile;
  const h=clamp(item.spriteHeightPx*.039,.22,2.99),w=clamp(item.widthPx*.030,.22,1.34);
  if(form==='lily'){
    const n=/pads/.test(name)?7:/water/.test(name)?3:1;
    for(let i=0;i<n;i++){
      const a=i*2.399, r=n===1?0:w*.46*Math.sqrt(i/n),x=Math.cos(a)*r,z=Math.sin(a)*r*.72;
      ball(x,.014,z,w*.32/Math.sqrt(n),.018,w*.27/Math.sqrt(n),'leaf',false);
      if(/water/.test(name)&&i===0){
        for(let j=0;j<(high?11:7);j++){
          const a0=j*tau/(high?11:7);beam([x,.018,z],[x+Math.cos(a0)*.093,.070,z+Math.sin(a0)*.093],.027,'petal',.004,high?7:4);
        }
        ball(x,.078,z,.038,.023,.043,'straw',true);
      }
    }
    return;
  }
  if(form==='mushroom'){
    const n=name.endsWith('s')?4+(item.phase%4):1;
    for(let i=0;i<n;i++){
      const a=i*2.399,r=n===1?0:w*.46*Math.sqrt(i/n),x=Math.cos(a)*r,z=Math.sin(a)*r*.79;
      const height=h*(.48+.31*random(i)),size=w*(n===1?.31:.13);
      beam([x,0,z],[x+.023,height,z],Math.max(.015,size*.26),'linen',size*.165,high?10:6);
      lathe(k,[[0,-.017],[size,-.014],[size,.012],[size*.73,size*.45],[size*.30,size*.64],[0,size*.66]],x+.023,height,z);
      if(high&&item.phase>=0xD15&&item.phase<=0xD16)for(let j=0;j<7;j++){
        const a0=j*2.39;ball(x+Math.cos(a0)*size*.66,height+.025+random(j)*.022,z+Math.sin(a0)*size*.59,.011,.006,.010,'linen',true,true);
      }
    }
    return;
  }
  if(form==='cactus'){
    const tall=item.phase===0xD26||name==='pipe cactus';
    for(let i=0;i<(tall?4:3);i++){
      const a=i*2.39,x=Math.cos(a)*w*.24,z=Math.sin(a)*w*.20,y=h*(i===0?.83:.45+.18*random(i));
      const r=clamp(w*.20,.064,.167);
      beam([x,0,z],[x,y,z],r,'leaf',r*.85,high?12:7);
      ball(x,y,z,r*.86,r*.82,r*.86,'leaf');
      if(high)for(let j=0;j<8;j++){const a0=j*tau/8;beam([x+Math.cos(a0)*r,.056,z+Math.sin(a0)*r],[x+Math.cos(a0)*r*.88,y,z+Math.sin(a0)*r*.88],.013,'stem',.007,6);}
    }
    return;
  }
  if(form==='produce'){
    const grow=/plant|cotton|carrots|sprouts/.test(name)&&item.spriteHeightPx>17;
    const tall=/onion|carrot|turnip|ear of corn/.test(name);
    const leafy=/cabbage|lettuce|sprouts/.test(name);
    const r=clamp(w*.34,.065,.43);
    if(grow||leafy){
      const detail=[];
      for(let i=0;i<8;i++){
        const a=i*2.4,l=.22+r*1.13;
        const x=Math.cos(a)*r*.44,z=Math.sin(a)*r*.46,y=grow?h*.38+random(i)*h*.44:r*.56;
        if(grow)beam([0,0,0],[x,y,z],.012,'stem',.008,high?8:5);
        detail.push({x,y,z,l,w:r*.36,a,tilt:.32+random(i)*.68});
        if(grow&&!leafy)ball(x,y-.07,z,r*.39,r*.34,r*.36,'skin',true);
      }
      if(leafy)ball(0,r*.46,0,r,r*.72,r,'leaf',true);
      leaves(k,detail);
    }else{
      ball(0,tall?r*.94:r*.70,0,tall?r*.45:r,tall?r*.93:r*.72,tall?r*.45:r,'skin',false);
      if(/pumpkin|melon|squash|gourd/.test(name)){
        for(let i=0;i<(high?9:6);i++){
          const a=i*2.399;
          ball(Math.cos(a)*r*.55,r*.62,Math.sin(a)*r*.55,r*.46,r*.57,r*.48,'skin');
        }
      }
      if(/carrot|onion|turnip|pumpkin|gourd/.test(name)){
        for(let i=0;i<3;i++)beam([0,tall?r*1.75:r*1.25,0],[(i-1)*r*.58,tall?r*2.50:r*1.60,.047],.012,'stem',.003,high?8:5);
      }
    }
    return;
  }
  const nodes=[],carpet=form==='hedge';
  const count=carpet?11:item.floating?(high?46:26):item.sparse?7:14;
  const role=narrowRole(name,true);
  for(let i=0;i<count;i++){
    const a=i*2.399,x=Math.cos(a)*w*(.12+.27*random(i)),z=Math.sin(a)*w*(.12+.25*random(i+1));
    const y=h*(.35+.53*random(i+15)),tip=[x+Math.cos(a)*w*.24,y,z+Math.sin(a)*w*.19];
    if(item.floating){
      const r=.37*Math.sqrt(i/count);
      ball(Math.cos(a)*r,.017+((i*7)%13)*.004,Math.sin(a)*r,.012,.008,.014,'petal',true);
      continue;
    }
    if(carpet){
      ball(x,y*.64,z,w*.28,Math.max(.11,h*.245),w*.26,'foliage',true);
      nodes.push(...group(k,x,y*.64,z,w*.277,h*.25,w*.227,i,high?13:4));
      continue;
    }
    const hang=form==='bundle',surface=form==='vine'||form==='trellis'||hang;
    const foot=hang?[x*.35,h,.017]:surface?[x*.46,.05,0]:[x*.68,0,z*.68];
    if(surface){
      rod([foot,[x*.37,y*.40,z*.50],[tip[0],y,tip[2]]],high?.010:.014,'stem');
    }else if(!['grass','weed'].includes(form)||i%3===0){
      beam(foot,tip,.008,'stem',.003,high?7:4);
    }
    for(let j=0;j<(high?4:3);j++){
      const u=.36+j*(high?.17:.22);
      nodes.push({x:mix(foot[0],tip[0],u),y:mix(foot[1],tip[1],u),z:mix(foot[2],tip[2],u),
        w:form==='grass'||form==='weed'?w*.045:w*.079,l:w*(.23+.13*random(i+j)),a:a+(j%2?1:-1)*.89,
        tilt:form==='grass'||form==='weed'?.93-.32*random(j+i):.17-.50*random(i*5+j)});
    }
    if(form==='flower'){
      const r=clamp(w*.058,.024,.065);
      for(let petal=0;petal<(high?5:3);petal++){
        const angle=petal*tau/(high?5:3);
        ball(tip[0]+Math.cos(angle)*r*.54,y+.021,tip[2]+Math.sin(angle)*r*.54,r*.55,r*.41,r*.53,'petal',true);
      }
      ball(tip[0],y+.016,tip[2],r*.43,r*.34,r*.45,'straw',true);
    }else if(['wheat','cattails','corn stalk','pampas grass','cotton'].includes(name)){
      ball(tip[0],y,tip[2],.028,h*.108,.034,role,false);
    }
  }
  if(form==='trellis'){
    for(const x of [-.36,.36])beam([x,0,0],[x,h*.93,0],.036,'bark',.026,high?8:5);
    for(const h0 of [h*.40,h*.79])beam([-.39,h0,0],[.39,h0,0],.033,'bark',.022);
    for(let i=0;i<8;i++){const x=(random(i)-.5)*.54;ball(x,h*.36+random(i+5)*h*.48,.08,.045,.060,.041,'fruit',true);}
  }
  leaves(k,nodes);
}

export function plants(k,item){
  if(['crown','tree','treeSliver','crownSliver','conifer'].includes(item.profile))canopy(k,item);
  else if(['palm','fern'].includes(item.profile))fronds(k,item);
  else if(item.profile==='deadwood'){
    const {beam,ball,high,move,random}=k,w=clamp(item.widthPx*.041,.30,1.78);
    move(item.diagonal<0?1:0);
    if(item.kind==='tree stump'){
      const h=clamp(item.spriteHeightPx*.036,.22,1.16);
      beam([0,0,0],[0,h,0],w*.29,'skin',w*.19,high?13:8);
      ball(0,h,-.012,w*.20,.032,w*.195,'endgrain');
      for(let i=0;i<4;i++){const a=i*tau/4;beam([0,.061,0],[Math.cos(a)*w*.55,.007,Math.sin(a)*w*.55],w*.14,'skin',.022,high?8:5);}
    }else for(let i=0;i<(high?6:4);i++){
      const r=w*(i===0?.091:.035),s=(random(i)-.50)*w*.64;
      beam([-w*.49+s*.32,r,s],[w*.47-s*.55,r*1.45,-s],r,'skin',r*.59,high?9:6);
    }
  }else vegetation(k,item);
}
