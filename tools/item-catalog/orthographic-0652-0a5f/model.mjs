import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { surfaceFamily } from '../../house-3d/fantasy-style.mjs';
import { kit, floor, roof, hearth, release } from '../orthographic-042c-0651/model.mjs';
import { door, steps, decking, fence, rail, suspension, ladder, curtain } from './architecture.mjs';
import { furniture, torch, household } from './furniture.mjs';
import { props } from './props.mjs';

export { release };
export const output=new URL('../../../art/item/0652-0a5f-orthographic-v2/',import.meta.url);
export const spec=fetch(new URL('design.json',import.meta.url)).then(response=>response.json());

const fixed={
  ember:'#e8631f',flame:'#ffc16c',wax:'#ece5d6',void:'#251c19',eye:'#252020',glint:'#d9e3d7'
};
const surfaces={
  steel:['iron','#9c9c9c'],cratemetal:['iron','#677677'],hinge:['iron','#4e4d49'],endgrain:['oak','#b08451'],
  trim:['sand','#b6a180'],timber:['oak','#91623c'],tread:['limestone','#b5b2a6'],flue:['mortar','#6f5447'],
  strap:['rope','#b5a890'],mirror:['glass','#a6b3ae'],lensDark:['glass','#889083'],linen:['canvas','#ded8c0'],rope:['rope','#936c3f'],
  bronze:['bronze','#c49b50'],redcloth:['redcloth','#8f2c29'],joints:['mortar','#47382e'],
  rim:['paleoak','#966e41'],paper:['canvas','#a18c57'],cork:['oak','#8e633f'],ebony:['ebony','#3b3434'],
  ash:['cave','#67584a'],roofFrame:['oak','#966c3c'],cyan:['crystal','#65bdda'],water:['water','#b9dce5'],
  fruit:['fruit','#9b3025'],fin:['fish','#a49b99'],ale:['ceramic','#ca943d'],leaf:['fruit','#677d39'],
  roast:['roast','#9b6037'],crust:['bread','#985c33'],fat:['freshfood','#e7a985'],hide:['hide','#a07550']
};
const cloth=['redcloth','canvas'];
const wood=['paleoak','oak','redwood','ebony','rattan','rope'];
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
    const color=bare?'#b5a38c':fixed[role],lit=['ember','flame'].includes(role);
    return new THREE.MeshStandardMaterial({name:role,color,roughness:.87,emissive:lit&&!bare?color:'#000000',emissiveIntensity:lit?.67:0});
  }
  const [atlas,color]=role==='skin'?[item.skin,null]:role==='tread'?[item.skin,null]:
    role==='brace'?[item.skin,null]:surfaces[role];
  const shade=bare?new THREE.Color(wood.includes(atlas)?'#ad9471':'#ada092'):color?new THREE.Color(color)
    :new THREE.Color().setRGB(...item.palette.map(c=>c/255),THREE.SRGBColorSpace);
  if(!bare&&role==='tread')shade.multiplyScalar(1.17);
  const maps=bare||geometryOnly?{}:await textureMaps(lod,condition,atlas);
  const translucent=!bare&&(role==='water'||atlas==='glass'&&role==='skin'||atlas==='crystal'&&item.form!=='device');
  const strength=condition==='aged'?.77:.51;
  return new THREE.MeshStandardMaterial({name:role,color:shade,...maps,roughness:bare?.88:1,metalness:bare?0:1,
    side:item.form==='roof'||cloth.includes(atlas)?THREE.DoubleSide:THREE.FrontSide,
    // Fully opaque surfaces retain normal glTF culling and depth behavior.
    transparent:translucent,opacity:translucent?.83:1,depthWrite:!translucent,
    aoMapIntensity:.92,normalScale:new THREE.Vector2(strength,strength),
    userData:{atlas,uvGroup:wood.includes(atlas)?'wood':cloth.includes(atlas)?'cloth':role==='skin'?'mineral':'detail',
      hueChannel:'baseColor',condition,normalStrength:strength}});
}

const builders={door,steps,deck:decking,fence,gate:fence,rail,bridge:suspension,ladder,curtain,furniture,lighting:torch,household,
  surface:floor,flatRoof:floor,roof,hearth};
const modular=new Set(['steps','deck','surface','flatRoof','roof','fence','gate','rail','bridge','door','hearth','ladder','curtain']);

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
  const fx=prop?clamp(item.widthPx/Math.max(1,first[2]-first[0]),.35,2.18):1;
  const interim=extents(fx,1);
  const fy=prop?clamp(item.spriteHeightPx/Math.max(1,interim[3]-interim[1]),.55,2.28):1;
  const [left,top,right,bottom]=extents(fx,fy);
  const expectedX=(target[0]+target[2])/2-item.foot[0],expectedY=(target[1]+target[3])/2-item.foot[1];
  const attachment=prop||['door','fence','gate','rail','bridge','hearth','ladder','curtain'].includes(item.form);
  const x=attachment?clamp((expectedX-(right+left)/2)/(2*px),-.71,.71):0;
  const sharedGrid=['steps','deck','surface','flatRoof'].includes(item.form);
  const y=sharedGrid?0:clamp(((top+bottom)/2-expectedY)/pz,-1.1,2.6);
  return {scale:[fx,fy,fx],offset:[x,y,-x]};
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue='',geometryOnly=false}={}){
  const design=await spec,item=design.items[graphic];
  if(!item||!['high','low'].includes(lod)||!['new','aged'].includes(condition))throw Error('无效 Graphic 或材质。');
  const half=design.tileM/2, k=kit(lod==='high',parseInt(graphic,16));
  const builder=builders[item.form]??props;
  builder(k,item,half);
  // Fit both LODs against the same low-poly reference to preserve attachment points.
  const reference=lod==='low'?k:kit(false,parseInt(graphic,16));
  if(reference!==k)builder(reference,item,half);
  const {scale,offset}=fitProjection(item,reference.parts);
  const model=new THREE.Group();
  model.name=`0x${graphic} · ${item.name}`;
  model.userData={graphic,lod,condition,hue:hue||null,assetVersion:design.version,pivotM:[0,0,0],visualOffsetM:offset,fitScale:scale,
    heightZ:item.heightZ,collisionHeightM:item.height,axis:item.axes[0],form:item.form,profile:item.profile??item.style??null,
    doorSwing:item.swing??null,hinge:item.hinge??null};
  const meshes=await Promise.all(Object.entries(k.parts).map(async ([role,data])=>{
    const g=new THREE.BufferGeometry();
    for(const [attr,values] of Object.entries(data))g.setAttribute(attr,new THREE.Float32BufferAttribute(values,attr==='uv'?2:3));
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
