import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { surfaceFamily } from '../../house-3d/fantasy-style.mjs';
import { kit, release } from '../orthographic-042c-0651/model.mjs';
import { terrain, waterwork } from './terrain.mjs';
import { laboratory, fixture, firework } from './workshop.mjs';
import { labels, textile, fruit, masonry, magic, botanical, misc, display } from './decor.mjs';
import { scenery as displayScenery } from '../orthographic-1270-16fe/objects.mjs';

export { release };
export const output=new URL('../../../art/item/16ff-1b02-orthographic-v2/',import.meta.url);
export const spec=fetch(new URL('design.json',import.meta.url)).then(response=>response.json());

const fixed={
  ember:'#e8631f',flame:'#ffc16c',void:'#251c19',eye:'#252020',glint:'#d9e3d7',magic:'#73b9fd',ice:'#bce1f0',lamplight:'#ffdc75'
};
const surfaces={
  steel:['iron','#a1a4a8'],cratemetal:['iron','#687675'],hinge:['iron','#413e39'],endgrain:['oak','#c19a63'],
  trim:['sand','#c6955a'],timber:['oak','woodTint'],tread:['limestone','#b9b1a0'],flue:['mortar','#6c5141'],
  brass:['bronze','#c5a351'],bronze:['bronze','#bc9848'],linen:['linen','#e6e5dc'],bedlinen:['linen','clothTint'],
  bedwool:['wool','clothTint'],wool:['wool','#a29e91'],sail:['canvas','#c5b18d'],liner:['linen','clothTint'],
  rope:['rope','#a68d5d'],fringe:['rope','palette'],thread:['linen','accent'],velvet:['wool','#7e2222'],
  bookred:['leather','#a35039'],bookgreen:['leather','#386744'],bookblue:['leather','#36587a'],bookochre:['leather','#c99c58'],
  redwood:['redwood','#783a27'],ebony:['ebony','#3c3334'],joints:['mortar','#594632'],ink:['obsidian','#2d2621'],
  paper:['paper','#d4c5a4'],picture:['picture','#ffffff'],linework:['paper','#aa6f37'],leather:['leather','#614334'],
  signface:['oak','palette'],flagred:['paint','#9e3027'],flagblue:['paint','#244a71'],flagivory:['paint','#c9c3a6'],
  flagpurple:['paint','#703f88'],flaggold:['paint','#c79432'],flaggreen:['paint','#396e40'],flagblack:['paint','#333435'],
  flagorange:['paint','#bd6431'],
  cork:['oak','#917448'],clear:['glass','#bfd8d4'],frosted:['glass','#6b6d66'],water:['water','#376e83'],orb:['crystal','palette'],
  portal:['portal','#f43f8d'],portalcore:['portal','#ffb2cc'],blue:['paint','#4078a7'],violet:['paint','#9766ae'],
  red:['paint','#9c3226'],fin:['fish','#5c776e'],charcoal:['charcoal','#392e28'],leaf:['leaf','leafTint'],
  foliage:['leaf','leafTint'],stem:['leaf','leafTint'],bark:['bark','woodTint'],straw:['thatch','#c4a052'],
  petal:['petal','accent'],fruit:['fruit','accent'],silver:['silver','#c9c6bd'],glass:['glass','palette'],thatch:['thatch','#b98b4a'],iron:['iron','#818994'],
  marble:['limestone','#bdb9a6'],limestone:['limestone','#a9a498'],bone:['bone','#d0b990'],
  reed:['rattan','#9c914f'],cave:['cave','#746d60'],mortar:['mortar','#484138'],engraving:['mortar','#584e43'],
  hide:['hide','#a67b4f'],string:['linen','#d3b988'],target:['target','#f8e6ca'],soil:['earth','#745941'],
  clay:['ceramic','#ad784b'],earth:['earth','#5a4e32'],crystal:['crystal','accent'],emerald:['crystal','#298c51'],
  flower:['petal','accent'],fluid:['glass','palette'],blood:['blood','#7b1520'],crust:['bread','#9c613b'],
  globe:['globe','#b59c71'],mist:['glass','leafTint'],portallight:['portal','#a1a7ff'],
  basswood:['oak','#9b7651'],rimwood:['oak','woodTint'],wrought:['iron','#666b69'],rimstone:['graystone','#bab4ae'],
  relief:['graystone','#655b53'],lichen:['leaf','#61704f'],borderstone:['graystone','#a69a86'],inlay:['bronze','accent'],
  accentstone:['sand','#cfaa75'],ivory:['bone','#e9dec7'],lava:['molten','#d87b30'],melt:['molten','#ffb146'],
  shadow:['obsidian','#2d231c'],lens:['glass','#263f45'],slime:['water','#739d20'],grape:['fruit','#674587'],furtrim:['fur','#dedad1'],
  signgold:['bronze','#caa35c'],borderthread:['linen','accent'],tableblue:['linen','#445f78'],bookamber:['leather','#b46f37'],
  grain:['thatch','#ddb24c'],mapline:['paper','#80694d'],pewter:['pewter','#b3adaa'],carrot:['fruit','#d88339'],potato:['bread','#a88957'],
  cooked:['roast','#763d25'],rawmeat:['freshfood','#a86755'],broth:['water','#a84120'],bread:['bread','#c99051'],bristle:['fur','#aca07a'],wax:['wax','#eee0ad'],
  lampglass:['glass','palette'],crystalglow:['luminous','#d0ddf7'],beacon:['beacon','#ffe596'],mosaicmark:['marble','#fff1d0'],
  poolwater:['water','#326cb2'],snowtop:['snow','#e1e5e6'],wave:['water','#a4def5'],spray:['water','#dae5e8'],slateedge:['slate','#505a56'],
  lavafall:['lavafall','#ffcb48'],glass:['glass','#bdcad5'],liquid:['glass','accent'],yellowfruit:['fruit','#e0cb41'],
  redgem:['crystal','#db4239'],greengem:['crystal','#39ac79'],bluegem:['crystal','#4a7dc1'],gemfacet:['silver','#cad5df'],
  amber:['crystal','#b58c43'],metalaccent:['bronze','#b88f59'],blueportal:['portal','#577aff'],redportal:['portal','#d74588'],
  portalcore:['portal','#e2c7ee'],moon:['moon','#ffffff'],basalt:['basalt','#595651'],wax:['wax','#eae2c0'],
  panel:['panel','#a89b84'],fabricEdge:['linen','palette'],
  sugar:['snow','#efeee5'],stem:['leaf','#57743f'],rose:['petal','accent'],herbroot:['bark','#987649'],
  straw:['thatch','#af9352'],tactile:['linen','#aaa18c'],treasurewood:['redwood','#7f473b'],
  embertex:['molten','#f07828'],flametex:['flame','#ffc673'],sand:['sand','#caa974'],
  ale:['glass','#ac652c'],fur:['fur','palette']
};
const cloth=new Set(['velvet','wool','linen','canvas','rope']);
const wood=new Set(['paleoak','oak','redwood','ebony','bark']);
const paletteKeys=['palette','leafTint','woodTint','clothTint','accent'];
const texCache=new Map(),loader=new THREE.TextureLoader();

async function textureMaps(lod,condition,atlas){
  const key=`${lod}/${atlas}-${condition}`;
  if(!texCache.has(key)){
    const load=Promise.all(['albedo','normal','orm'].map(
      channel=>loader.loadAsync(new URL(`textures/${key}-${channel}.png`,output).href)
    )).then(([map,normalMap,orm])=>{
      map.colorSpace=THREE.SRGBColorSpace;
      for(const texture of [map,normalMap,orm])texture.anisotropy=8;
      return {map,normalMap,aoMap:orm,roughnessMap:orm,metalnessMap:orm};
    }).catch(error=>{texCache.delete(key);throw error;});
    texCache.set(key,load);
  }
  return texCache.get(key);
}

async function makeSurface(item,role,lod,condition,bare,geometryOnly){
  if(role in fixed){
    const color=bare?'#b5a38c':fixed[role],lit=['ember','flame','lamplight','magic','ice'].includes(role);
    return new THREE.MeshStandardMaterial({name:role,color,roughness:.87,emissive:lit&&!bare?color:'#000000',emissiveIntensity:lit?.67:0});
  }
  const atlasSkin=item.skin==='bannercloth'?'banner_border':item.skin;
  const labelAtlas=`label_${item.phase.toString(16)}`;
  const surface=role==='skin'?[atlasSkin,'palette']:role==='label'?[labelAtlas,'#fffaf0']:surfaces[role];
  if(!surface)throw Error(`Material role ${role} needed by ${item.name}`);
  const [atlas,color]=surface;
  const shade=bare?new THREE.Color(wood.has(atlas)?'#ad9471':'#ada092'):paletteKeys.includes(color)?
    new THREE.Color().setRGB(...item[color].map(c=>c/255),THREE.SRGBColorSpace):new THREE.Color(color);
  if(!bare&&role==='leaf')shade.multiplyScalar(1.19);
  if(!bare&&atlas.startsWith('banner_'))shade.lerp(new THREE.Color('#e0d6bd'),.32);
  if(!bare&&item.form==='tile'&&item.skin==='basalt'&&role==='skin')shade.set('#514b46');
  if(!bare&&item.skin==='mosaic'&&role==='skin')shade.set('#584923');
  if(!bare&&item.profile==='forge'&&role==='skin')shade.set('#979189');
  const maps=bare||geometryOnly?{}:await textureMaps(lod,condition,atlas);
  const translucent=!bare&&(['clear','water','poolwater','glass','lens','lampglass','crystalglow','slime','redportal','blueportal','portalcore','spray','wave'].includes(role)||item.blank||atlas==='glass');
  const strength=condition==='aged'?.73:.53;
  const luminous=['lava','lavafall','melt','crystalglow','lampglass','beacon','slime','blueportal','redportal','portalcore','embertex','flametex'].includes(role);
  const glow=!bare&&luminous?(condition==='aged'?.62:.88):0;
  return new THREE.MeshStandardMaterial({name:role,color:shade,...maps,roughness:bare?.88:1,metalness:bare?0:1,
    side:cloth.has(atlas)||atlas.startsWith('banner_')||['leaf','fin','fringe','wool','hide'].includes(role)||item.form==='textile'||item.form==='tile'||item.form==='waterwork'?THREE.DoubleSide:THREE.FrontSide,
    transparent:translucent,opacity:translucent?(item.blank?0:role==='mist'?.36:role==='clear'?.28:(role==='water'||role==='poolwater')?.84:role==='glass'?.47:role==='spray'?.65:.76):1,depthWrite:!translucent,
    emissive:glow?shade:'#000000',emissiveMap:glow?maps.map:null,emissiveIntensity:glow,aoMapIntensity:.91,normalScale:new THREE.Vector2(strength,strength),
    userData:{atlas,uvGroup:wood.has(atlas)?'wood':role==='skin'?'mineral':'detail',
      hueChannel:'baseColor',emissiveAtlas:Boolean(glow),condition,normalStrength:strength}});
}

function scenery(k,item){
  if(item.style!=='trim')return displayScenery(k,item);
  const {box,move}=k;
  move(0);
  box(.275,.056,.87,0,.051,0,'timber',.015);
  box(.094,.017,.58,-.036,.088,.069,'steel',.008);
  box(.112,.024,.226,-.046,.091,.254,'rimstone',.012);
  box(.029,.025,.711,.111,.087,0,'rimwood',.004);
  if(k.high)for(const z of [-.322,-.198,.191,.324])box(.021,.016,.021,.099,.099,z,'iron',.004);
}
function marker(k){
  // The original has a transparent canvas. The minuscule marker is only visible in bare review.
  k.box(.25,.038,.25,0,.019,0,'skin',.006);
}
const builders={marker,tile:terrain,waterwork,scenery,fixture,laboratory,prop:misc,magic,botanical,firework,textile,
  monument:masonry,labels,fruit,natural:rocks,display};
const modular=new Set(['marker','tile']);

function rocks(k,item){
  const {ball,move,high,random,put}=k,ore=item.style==='ore';
  move(item.axes[0]==='z'?1:0);
  const width=THREE.MathUtils.clamp(item.widthPx*.023,.29,1.12), height=THREE.MathUtils.clamp(item.spriteHeightPx*.027,.18,2.12);
  const count=item.phase>=0x1774&&item.phase%4===0?3:1;
  for(let j=0;j<count;j++){
    const x=(j-(count-1)/2)*width*.36,z=j%2*.078;
    const g=new THREE.IcosahedronGeometry(1,high?2:1);
    const p=g.attributes.position;
    for(let i=0;i<p.count;i++){
      const u=p.getX(i),v=p.getY(i),t=p.getZ(i);
      const f=1+.169*Math.sin(u*14.21+v*10.81+t*8.27+item.phase)+.079*Math.cos(v*19-u*23);
      p.setXYZ(i,u*width*.49*f/(count===1?1:1.68),Math.max(-.80,v)*height*.516*f,t*width*.39*f/(count===1?1:1.61));
    }
    g.computeVertexNormals();
    put(g,'skin',[x,height*.43,z]);
    if(ore)for(let i=0;i<(high?11:7);i++){
      const a=i*2.399,heightT=.23+(random(i)*.48),r=Math.sqrt(1-Math.pow(heightT*2-1,2))*width*.49;
      ball(Math.cos(a)*r,heightT*height,Math.sin(a)*r*.81,.034,.051,.031,['redgem','greengem','bluegem','gemfacet'][i%4],true);
    }
  }
}


function fitProjection(item,parts){
  const px=22/1.16,pz=4/.126;
  const bins=Object.values(parts);
  const extents=(factorX,factorY)=>{
    const b=[Infinity,Infinity,-Infinity,-Infinity];
    for(const {position} of bins){
      for(let i=0;i<position.length;i+=3){
        const x=(position[i]-position[i+2])*px*factorX,y=(position[i]+position[i+2])*px*factorX-position[i+1]*pz*factorY;
        b[0]=Math.min(b[0],x);b[1]=Math.min(b[1],y);b[2]=Math.max(b[2],x);b[3]=Math.max(b[3],y);
      }
    }
    return b;
  };
  const target=item.spriteBox;
  const clamp=THREE.MathUtils.clamp,prop=!modular.has(item.form)||['fall','beacon'].includes(item.style);
  const first=extents(1,1);
  const fx=prop?clamp(item.widthPx/Math.max(1,first[2]-first[0]),.28,2.60):1;
  const interim=extents(fx,1);
  const fy=prop?clamp(item.spriteHeightPx/Math.max(1,interim[3]-interim[1]),.38,2.71):1;
  const [left,top,right,bottom]=extents(fx,fy);
  const expectedX=(target[0]+target[2])/2-item.foot[0],expectedY=(target[1]+target[3])/2-item.foot[1];
  const attachment=prop;
  const x=attachment?clamp((expectedX-(right+left)/2)/(2*px),-.71,.71):0;
  const sharedGrid=!prop;
  const y=sharedGrid?0:clamp(((top+bottom)/2-expectedY)/pz,-2.2,7.5);
  return {scale:[fx,fy,fx],offset:[x,y,-x]};
}

function expandedBounds(parts){
  const bounds=new THREE.Box3();
  const point=new THREE.Vector3();
  for(const {position} of Object.values(parts)){
    for(let i=0;i<position.length;i+=3)bounds.expandByPoint(point.fromArray(position,i));
  }
  return bounds;
}

function controlLODBounds(parts, reference, profile){
  const base=expandedBounds(reference),shape=expandedBounds(parts);
  const correction=[1,1,1],shift=[0,0,0];
  for(let a=0;a<3;a++){
    const min=shape.min.getComponent(a),max=shape.max.getComponent(a);
    const lower=base.min.getComponent(a),upper=base.max.getComponent(a);
    const delta=Math.max(Math.abs(min-lower),Math.abs(max-upper));
    if(delta<.027||max-min<.006)continue;
    const margin=a===1?.007:.010;
    correction[a]=THREE.MathUtils.clamp((upper-lower+2*margin)/(max-min),profile==='redwood tree'||profile==='redwood leaves'?.25:.62,1.33);
    shift[a]=((upper+lower)-(max+min)*correction[a])*.50;
  }
  return {correction,shift};
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue='',geometryOnly=false}={}){
  const design=await spec,item=design.items[graphic];
  if(!item||!['high','low'].includes(lod)||!['new','aged'].includes(condition))throw Error('无效 Graphic 或材质。');
  const half=design.tileM/2, k=kit(lod==='high',parseInt(graphic,16));
  const builder=builders[item.form];
  builder(k,item,half);
  // Fit both LODs against the same low-poly reference to preserve attachment points.
  const reference=lod==='low'?k:kit(false,parseInt(graphic,16));
  if(reference!==k)builder(reference,item,half);
  const {scale,offset}=fitProjection(item,reference.parts);
  const {correction,shift}=reference===k?{correction:[1,1,1],shift:[0,0,0]}:controlLODBounds(k.parts,reference.parts,item.profile);
  const model=new THREE.Group();
  model.name=`0x${graphic} · ${item.name}`;
  model.userData={graphic,lod,condition,hue:hue||null,assetVersion:design.version,pivotM:[0,0,0],visualOffsetM:offset,fitScale:scale,
    heightZ:item.heightZ,collisionHeightM:item.height,axis:item.axes[0],form:item.form,profile:item.profile??item.style??null,
    facetMask:item.cells?.length??null,transparentReference:item.blank};
  const meshes=await Promise.all(Object.entries(k.parts).map(async ([role,data])=>{
    const g=new THREE.BufferGeometry();
    for(const [attr,values] of Object.entries(data))g.setAttribute(attr,new THREE.Float32BufferAttribute(values,attr==='uv'?2:3));
    g.scale(...correction);
    g.translate(...shift);
    g.scale(...scale);
    g.translate(...offset);
    const mesh=new THREE.Mesh(g,await makeSurface(item,role,lod,condition,bare,geometryOnly));
    mesh.name=role;
    if(!bare&&hue&&mesh.material.userData.atlas){
      const original=mesh.material;
      applyComponentHue(mesh,surfaceFamily(original),hue);
      if(original!==mesh.material)original.dispose();
    }
    return mesh;
  }));
  model.add(...meshes);
  return model;
}

export async function exportModel(graphic,lod,condition,hue='',geometryOnly=false){
  const model=await build(graphic,lod,condition,{hue,geometryOnly});
  try{return await new GLTFExporter().parseAsync(model,{binary:true});}
  finally{release(model);}
}
