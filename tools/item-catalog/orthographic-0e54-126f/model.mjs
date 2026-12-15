import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { surfaceFamily } from '../../house-3d/fantasy-style.mjs';
import { kit, release } from '../orthographic-042c-0651/model.mjs';
import { gem, container, vessels, bags, jewelry, music, clothObjects, paperOrArt } from './decor.mjs';
import { fixtures, hardware, handtools, inkOrGame, smallMisc } from './workshop.mjs';
import { monuments, webs, effects, natural, scenery, dungeon, furniture, symbols, dragonLamp } from './dungeon.mjs';

export { release };
export const output=new URL('../../../art/item/0e54-126f-orthographic-v2/',import.meta.url);
export const spec=fetch(new URL('design.json',import.meta.url)).then(response=>response.json());

const fixed={
  ember:'#e8631f',flame:'#ffc16c',wax:'#ece5d6',void:'#251c19',eye:'#252020',glint:'#d9e3d7',magic:'#73b9fd',ice:'#bce1f0',lamplight:'#ffdc75'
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
  globe:['globe','#b59c71'],mist:['glass','leafTint'],portallight:['portal','#a1a7ff']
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
  const tintableGlow=['fireball','magical sparkles'].includes(item.profile)&&role in fixed;
  if(role in fixed&&!tintableGlow){
    const color=bare?'#b5a38c':fixed[role],lit=['ember','flame','lamplight','magic','ice'].includes(role);
    return new THREE.MeshStandardMaterial({name:role,color,roughness:.87,emissive:lit&&!bare?color:'#000000',emissiveIntensity:lit?.67:0});
  }
  const surface=tintableGlow?['portal',fixed[role]]:role==='skin'?[item.skin,'palette']:role==='picture'?['portrait'+item.picture,'#ffffff']:surfaces[role];
  if(!surface)throw Error(`Material role ${role} needed by ${item.name}`);
  const [atlas,color]=surface;
  const shade=bare?new THREE.Color(wood.has(atlas)?'#ad9471':'#ada092'):paletteKeys.includes(color)?
    new THREE.Color().setRGB(...item[color].map(c=>c/255),THREE.SRGBColorSpace):new THREE.Color(color);
  if(!bare&&role==='leaf')shade.multiplyScalar(1.19);
  if(!bare&&atlas.startsWith('rug'))shade.lerp(new THREE.Color('#f1e2ca'),.83);
  const maps=bare||geometryOnly?{}:await textureMaps(lod,condition,atlas);
  const translucent=!bare&&(['clear','water','orb','fluid','mist','portallight'].includes(role)||item.blank||atlas==='glass'||atlas==='portal');
  const strength=condition==='aged'?.72:.51,glow=!bare&&atlas==='portal'?(condition==='aged'?.66:.80):0;
  return new THREE.MeshStandardMaterial({name:role,color:shade,...maps,roughness:bare?.88:1,metalness:bare?0:1,
    side:cloth.has(atlas)||['leaf','fin','fringe','wool','hide'].includes(role)||item.form==='fabric'?THREE.DoubleSide:THREE.FrontSide,
    transparent:translucent,opacity:translucent?(item.blank?0:role==='mist'?.36:role==='clear'?.28:role==='water'?.89:.76):1,depthWrite:!translucent,
    emissive:glow?shade:'#000000',emissiveMap:glow?maps.map:null,emissiveIntensity:glow,aoMapIntensity:.91,normalScale:new THREE.Vector2(strength,strength),
    userData:{atlas,uvGroup:wood.has(atlas)?'wood':role==='skin'?'mineral':'detail',
      hueChannel:'baseColor',emissiveAtlas:Boolean(glow),condition,normalStrength:strength}});
}

function marker(k){
  // The original has a transparent canvas. The minuscule marker is only visible in bare review.
  k.box(.25,.038,.25,0,.019,0,'skin',.006);
}
const builders={marker,gem,chest:container,vessel:vessels,bag:bags,jewelry,music,fabric:clothObjects,frame:paperOrArt,
  paperwork:paperOrArt,fixture:fixtures,hardware,handtool:handtools,ink:inkOrGame,game:inkOrGame,food:smallMisc,reagent:smallMisc,
  monument:monuments,web:webs,effect:effects,natural,scenery,dungeon,furniture,symbol:symbols,lamp:dragonLamp};
const modular=new Set(['marker']);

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
  const clamp=THREE.MathUtils.clamp,prop=!modular.has(item.form);
  const first=extents(1,1);
  const fx=prop?clamp(item.widthPx/Math.max(1,first[2]-first[0]),.28,2.60):1;
  const interim=extents(fx,1);
  const fy=prop?clamp(item.spriteHeightPx/Math.max(1,interim[3]-interim[1]),.38,2.71):1;
  const [left,top,right,bottom]=extents(fx,fy);
  const expectedX=(target[0]+target[2])/2-item.foot[0],expectedY=(target[1]+target[3])/2-item.foot[1];
  const attachment=prop;
  const x=attachment?clamp((expectedX-(right+left)/2)/(2*px),-.71,.71):0;
  const sharedGrid=item.form==='marker'||['carpet','dungeon ramp','crumbling floor','grass mat','woven mat'].includes(item.profile);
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
    correction[a]=THREE.MathUtils.clamp((upper-lower+2*margin)/(max-min),profile==='treeSliver'?.25:.68,1.33);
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
