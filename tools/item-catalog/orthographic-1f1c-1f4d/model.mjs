import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { surfaceFamily } from '../../house-3d/fantasy-style.mjs';
import { kit, release } from '../orthographic-042c-0651/model.mjs';
import { shape } from './forms.mjs';

export { release };
export const output=new URL('../../../art/item/1f1c-1f4d-orthographic-v2/',import.meta.url);
export const spec=fetch(new URL('design.json',output)).then(response=>{
  if(!response.ok) throw Error('设计清单缺失。');
  return response.json();
});

const surfaces={
  parchment:['parchment','#fff1d0'],paperEdge:['paper','#caa47c'],ribbon:['linen','band'],
  bedcloth:['bedcloth','palette'],hem:['linen','#b69a72'],ink:['paper','#66412d'],
  red:['paint','#842e24'],basalt:['basalt','#6a6967'],brass:['bronze','#be9551'],
  violetCrystal:['crystal','palette'],rimstone:['graystone','#b9b3a0'],shadow:['obsidian','#2c2726'],
  ivory:['bone','#e9ddbd'],timber:['oak','woodTint'],rimwood:['oak','#925f39'],
  hinge:['iron','#615951'],signgold:['bronze','#c6a470'],relief:['graystone','#9c9280'],
  iron:['iron','#848485'],embertex:['molten','#f07828'],charcoal:['charcoal','#45301f'],
  flametex:['flame','#ffc66b'],linen:['linen','#cbbf9c'],
};
const paletteKeys=new Set(['palette','woodTint','band']);
const luminous=new Set(['violetCrystal','embertex','flametex']);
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
  const entry=role==='skin'?[item.skin,'palette']:surfaces[role];
  if(!entry)throw new Error('Missing material role '+role+' for '+item.name);
  const [atlas,color]=entry;
  const shade=bare?new THREE.Color('#b3a28f'):paletteKeys.has(color)?
    new THREE.Color().setRGB(...item[color].map(c=>c/255),THREE.SRGBColorSpace):new THREE.Color(color);
  const maps=bare||geometryOnly?{}:await textureMaps(lod,condition,atlas);
  const normalStrength=condition==='aged'?.73:.51;
  const glow=!bare&&luminous.has(role)?(condition==='aged'?.51:.74):0;
  return new THREE.MeshStandardMaterial({
    name:role,color:shade,...maps,roughness:bare?.85:1,metalness:bare?0:1,
    side:['bedcloth','parchment','linen'].includes(atlas)?THREE.DoubleSide:THREE.FrontSide,
    emissive:glow?shade:'#000000',emissiveMap:glow?maps.map:null,emissiveIntensity:glow,
    aoMapIntensity:.91,normalScale:new THREE.Vector2(normalStrength,normalStrength),
    userData:{atlas,hueChannel:'baseColor',emissiveAtlas:Boolean(glow),condition,normalStrength,
      uvGroup:atlas==='oak'?'wood':role==='skin'?'mineral':'detail'}
  });
}

const assemblyPart=item=>item.form==='bedroll';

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
  const clamp=THREE.MathUtils.clamp,prop=!assemblyPart(item);
  const first=extents(1,1);
  const fx=prop?clamp(item.widthPx/Math.max(1,first[2]-first[0]),.10,3.6):1;
  const interim=extents(fx,1);
  const fy=prop?clamp(item.spriteHeightPx/Math.max(1,interim[3]-interim[1]),.18,3.7):1;
  const [left,top,right,bottom]=extents(fx,fy);
  const expectedX=(target[0]+target[2])/2-item.foot[0],expectedY=(target[1]+target[3])/2-item.foot[1];
  const attachment=prop;
  const xOff=(expectedX-(right+left)/2)/(2*px);
  const x=attachment?clamp(xOff,-.71,.71):0;
  const sharedGrid=!prop;
  const yOff=((top+bottom)/2-expectedY)/pz;
  const y=sharedGrid?0:clamp(yOff,-2.2,4);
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

function controlLODBounds(parts, reference){
  const base=expandedBounds(reference),shape=expandedBounds(parts);
  const correction=[1,1,1],shift=[0,0,0];
  for(let a=0;a<3;a++){
    const min=shape.min.getComponent(a),max=shape.max.getComponent(a);
    const lower=base.min.getComponent(a),upper=base.max.getComponent(a);
    const delta=Math.max(Math.abs(min-lower),Math.abs(max-upper));
    if(delta<.001||max-min<.001)continue;
    correction[a]=(upper-lower)/(max-min);
    shift[a]=((upper+lower)-(max+min)*correction[a])*.50;
  }
  return {correction,shift};
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue='',geometryOnly=false}={}){
  const design=await spec,item=design.items[graphic];
  if(!item||!['high','low'].includes(lod)||!['new','aged'].includes(condition))throw Error('无效 Graphic 或材质。');
  const k=kit(lod==='high',parseInt(graphic,16));
  shape(k,item);
  // Fit both LODs against the same low-poly reference to preserve attachment points.
  const reference=lod==='low'?k:kit(false,parseInt(graphic,16));
  if(reference!==k)shape(reference,item);
  const {scale,offset}=fitProjection(item,reference.parts);
  const {correction,shift}=reference===k?{correction:[1,1,1],shift:[0,0,0]}:controlLODBounds(k.parts,reference.parts);
  const model=new THREE.Group();
  model.name=`0x${graphic} · ${item.name}`;
  model.userData={graphic,lod,condition,hue:hue||null,assetVersion:design.version,pivotM:[0,0,0],visualOffsetM:offset,fitScale:scale,
    heightZ:item.heightZ,collisionHeightM:item.height,axis:item.axes[0],joinEdge:item.seam,form:item.form,profile:item.profile??item.style??null,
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
