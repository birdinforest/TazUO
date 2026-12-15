import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { surfaceFamily } from '../../house-3d/fantasy-style.mjs';
import { kit, release } from '../orthographic-042c-0651/model.mjs';
import { shape } from './forms.mjs';

export { release };
export const output=new URL('../../../art/item/1b09-1f4d-hd-orthographic-v6/',import.meta.url);
export const spec=fetch(new URL('design.json',output)).then(response=>{
  if(!response.ok) throw Error('设计清单缺失。');
  return response.json();
});

const surfaces={
  spindleWood:['oak','#805c3e'],letteredWood:['letteredWood','#ffffff'],stitch:['linen','#b7a589'],
  cord:['cord','#ad8c61'],hideBag:['bagLeather','#b8a797'],bagTrim:['bagLeather','#a39582'],
  bagInterior:['bagLeather','#231c17'],feather:['linen','#e6dfd1'],featherShade:['linen','#b9ae98'],
  stoneFoot:['graystone','#c3baab'],stoneCrown:['graystone','#ffffff'],burntIron:['iron','#555054'],coal:['coal','#5d5261'],
  bedBacking:['linen','hdPalette'],scrollWriting:['parchment','#ffffff'],
  redRemnant:['wovenCanvas','#846251'],remnantLeather:['bagLeather','#8d6844'],
  ashCoal:['coal','#9b928d'],emberVein:['emberVein','#ff8032'],emberHot:['flame','#ff8738'],
  socket:['bronze','#90815e'],violetEdge:['crystal','#a860eb'],violetDeep:['crystal','#4e2689'],
  bone:['boneSurface','#efe0c1'],boneBreak:['boneSurface','#96704e'],blueRibbon:['linen','#405784'],
  parchment:['parchment','#fff1d0'],paperEdge:['paper','#caa47c'],ribbon:['linen','band'],
  bedcloth:['wovenCanvas','palette'],hem:['linen','#b69a72'],ink:['paper','#66412d'],
  red:['paint','#842e24'],basalt:['basalt','#6a6967'],brass:['bronze','#be9551'],
  violetCrystal:['crystal','palette'],rimstone:['graystone','#b9b3a0'],shadow:['obsidian','#2c2726'],
  ivory:['bone','#e9ddbd'],timber:['oak','woodTint'],rimwood:['oak','#925f39'],
  hinge:['iron','#615951'],signgold:['bronze','#c6a470'],relief:['graystone','#9c9280'],
  iron:['iron','#848485'],embertex:['molten','#f07828'],charcoal:['charcoal','#45301f'],
  flametex:['flame','#ffc66b'],linen:['linen','#cbbf9c'],
};
const paletteKeys=new Set(['palette','woodTint','band','hdPalette']);
const hdSurface={
  bonework:{bone:'bone',ivory:'bone'},
  scroll:{parchment:'paper',scrollWriting:'writing',ribbon:'ribbon'},
  bedroll:{bedcloth:'cloth'},
  sign:{letteredWood:'lettered'},
  pedestal:{skin:'stone',rimstone:'stone',stoneFoot:'stone',stoneCrown:'stoneCap'},
  brazier:{coal:'coal',ashCoal:'coal',emberVein:'ember'},
  tools:{hideBag:'leather',bagTrim:'leather'},
};
const fixedPigment=new Set(['emberVein','emberHot','embertex','flametex','shadow','bagInterior','letteredWood','scrollWriting']);
const luminous=new Set(['violetCrystal','violetEdge','violetDeep','embertex','emberVein','emberHot','flametex']);
const texCache=new Map(),loader=new THREE.TextureLoader();

async function textureMaps(lod,condition,atlas){
  const key=`${lod}/${atlas}-${condition}`;
  if(!texCache.has(key)){
    const load=Promise.all(['albedo','normal','orm'].map(
      channel=>loader.loadAsync(new URL(`textures/${key}-${channel}.png`,output).href)
    )).then(([map,normalMap,orm])=>{
      map.colorSpace=THREE.SRGBColorSpace;
      for(const texture of [map,normalMap,orm]){
        texture.anisotropy=8;
        // These UVs already use glTF's top-origin convention.
        texture.flipY=false;
      }
      return {map,normalMap,aoMap:orm,roughnessMap:orm,metalnessMap:orm};
    }).catch(error=>{texCache.delete(key);throw error;});
    texCache.set(key,load);
    if(texCache.size>72)texCache.delete(texCache.keys().next().value);
  }
  return texCache.get(key);
}

async function makeSurface(item,role,lod,condition,bare,geometryOnly){
  const entry=role==='skin'?[item.skin,'palette']:surfaces[role];
  if(!entry)throw new Error('Missing material role '+role+' for '+item.name);
  const [baseAtlas,color]=entry;
  const painted=hdSurface[item.form]?.[role];
  const atlas=painted?`${item.materialPrefix}-${painted}`:baseAtlas;
  const preserveTint=['ashCoal','bagTrim','stoneFoot'].includes(role);
  const shade=bare?new THREE.Color('#b3a28f'):painted&&!preserveTint?new THREE.Color('#ffffff'):paletteKeys.has(color)?
    new THREE.Color().setRGB(...item[color].map(c=>c/255),THREE.SRGBColorSpace):new THREE.Color(color);
  const maps=bare||geometryOnly?{}:await textureMaps(lod,condition,atlas);
  const normalStrength=condition==='aged'?.73:.51;
  const glow=!bare&&luminous.has(role)?(role==='emberHot'?2.45:role==='emberVein'?2.05:condition==='aged'?.51:.74):0;
  return new THREE.MeshStandardMaterial({
    name:role,color:shade,...maps,roughness:bare?.85:1,metalness:bare?0:1,
    side:['bedcloth','parchment','linen'].includes(atlas)?THREE.DoubleSide:THREE.FrontSide,
    emissive:glow?shade:'#000000',emissiveMap:glow?maps.map:null,emissiveIntensity:glow,
    aoMapIntensity:.91,normalScale:new THREE.Vector2(normalStrength,normalStrength),
    userData:{atlas,hueChannel:fixedPigment.has(role)?null:'baseColor',emissiveAtlas:Boolean(glow),condition,normalStrength,
      uvGroup:atlas==='oak'?'wood':role==='skin'?'mineral':'detail'}
  });
}

const assemblyPart=item=>item.form==='bedroll';

function fitProjection(item,parts,canonical){
  if(assemblyPart(item)||canonical)return {scale:[1,1,1],offset:[0,0,0]};
  const px=22/1.16,pz=4/.126;
  let left=Infinity,top=Infinity,right=-Infinity,bottom=-Infinity,lowest=Infinity;
  for(const {position} of Object.values(parts))for(let i=0;i<position.length;i+=3){
    const a=position[i],y=position[i+1],b=position[i+2];
    const x=(a-b)*px,screenY=(a+b)*px-y*pz;
    left=Math.min(left,x);right=Math.max(right,x);
    top=Math.min(top,screenY);bottom=Math.max(bottom,screenY);
    lowest=Math.min(lowest,y);
  }
  const target=item.fitSpriteBox??item.spriteBox;
  const targetX=(target[0]+target[2])/2-item.foot[0],targetY=(target[1]+target[3])/2-item.foot[1];
  const widthScale=(target[2]-target[0])/Math.max(1,right-left),heightScale=(target[3]-target[1])/Math.max(1,bottom-top);
  const s=THREE.MathUtils.clamp(item.form==='skull'?Math.min(widthScale,heightScale):Math.sqrt(widthScale*heightScale),.25,3.2);
  const shiftX=targetX-(left+right)*s/2,shiftY=targetY-(top+bottom)*s/2;
  if(item.form==='skull'||item.form==='bonework'&&item.spriteHeightPx<=50){
    const y=-lowest*s;
    const horizontal=(shiftY+y*pz)/px;
    return {scale:[s,s,s],offset:[(horizontal+shiftX/px)/2,y,(horizontal-shiftX/px)/2]};
  }
  return {scale:[s,s,s],offset:[shiftX/(2*px),-shiftY/pz,-shiftX/(2*px)]};
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue='',geometryOnly=false,canonical=false}={}){
  const design=await spec,item=design.items[graphic];
  if(!item||!['high','low'].includes(lod)||!['new','aged'].includes(condition))throw Error('无效 Graphic 或材质。');
  const k=kit(lod==='high',parseInt(graphic,16));
  shape(k,item,{canonical});
  // Fit both LODs against the same low-poly reference to preserve attachment points.
  const reference=lod==='low'?k:kit(false,parseInt(graphic,16));
  if(reference!==k)shape(reference,item,{canonical});
  const {scale,offset}=fitProjection(item,reference.parts,canonical);
  const applied=!canonical&&item.poseFit;
  const yaw=applied?item.poseFit.yawRad:0;
  const size=applied?[item.poseFit.uniformScale,item.poseFit.uniformScale,item.poseFit.uniformScale]:scale;
  const location=applied?item.poseFit.offsetM:offset;
  const model=new THREE.Group();
  model.name=`0x${graphic} · ${item.name}`;
  model.userData={graphic,lod,condition,hue:hue||null,assetVersion:design.version,pivotM:[0,0,0],visualOffsetM:location,fitScale:size,fitYawRad:yaw,
    heightZ:item.heightZ,collisionHeightM:item.height,axis:item.axes[0],viewCoordinates:canonical?'object-rest':'placement',fitPolicy:item.fitPolicy,joinEdge:item.seam,form:item.form,profile:item.profile??item.style??null,
    facetMask:item.cells?.length??null,transparentReference:item.blank};
  const meshes=await Promise.all(Object.entries(k.parts).map(async ([role,data])=>{
    const g=new THREE.BufferGeometry();
    for(const [attr,values] of Object.entries(data))g.setAttribute(attr,new THREE.Float32BufferAttribute(values,attr==='uv'?2:3));
    if(['letteredWood','scrollWriting','bedcloth'].includes(role)){
      const uv=g.attributes.uv;
      for(let i=0;i<uv.count;i++)uv.setY(i,1-uv.getY(i));
    }
    g.rotateY(yaw);
    g.scale(...size);
    g.translate(...location);
    const mesh=new THREE.Mesh(g,await makeSurface(item,role,lod,condition,bare,geometryOnly));
    mesh.name=role;
    if(!bare&&hue&&mesh.material.userData.hueChannel){
      const original=mesh.material;
      applyComponentHue(mesh,surfaceFamily(original),hue);
      if(original!==mesh.material)original.dispose();
    }
    return mesh;
  }));
  model.add(...meshes);
  return model;
}

export async function exportModel(graphic,lod,condition,hue='',geometryOnly=false,canonical=false){
  const model=await build(graphic,lod,condition,{hue,geometryOnly,canonical});
  try{return await new GLTFExporter().parseAsync(model,{binary:true});}
  finally{release(model);}
}
