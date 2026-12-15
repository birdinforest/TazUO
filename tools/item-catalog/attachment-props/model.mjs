import * as T from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';
import { shape, items } from './forms.mjs';

export {items};
export const output=new URL('../../../art/item/attachment-props-v1/',import.meta.url);
export const file=(id,lod,state)=>new URL(`models/${id}-${lod}-${state}.glb`,output);
const dyeRoles=new Set(['boot','bootBand','hide','strap','rim','ribbon']);
const maps=new Map(), loader=new T.TextureLoader();

async function textures(id,role,lod,state) {
  const key=`${id}/${lod}/${role}-${state}`;
  if(!maps.has(key)) {
    maps.set(key,Promise.all(['albedo','normal','orm'].map(channel=>
      loader.loadAsync(new URL(`textures/${key}-${channel}.png`,output).href)))
      .then(([map,normalMap,orm])=>{
        map.colorSpace=T.SRGBColorSpace;
        for(const texture of [map,normalMap,orm]) texture.anisotropy=4;
        return {map,normalMap,aoMap:orm,roughnessMap:orm,metalnessMap:orm};
      }).catch(error=>{maps.delete(key);throw error;}));
  }
  return maps.get(key);
}

export async function build(id,lod='high',state='aged',bare=false) {
  const group=new T.Group();
  group.name=`${id} ${items[id].name}`;
  group.userData={reference:id,assetVersion:'attachment-props-v1',lod,state,pivot:[0,0,0],pivotMeaning:items[id].pivot};
  group.add(...await Promise.all(shape(id,lod==='high').map(async ([role,g])=>{
    const painted=bare?{}:await textures(id,role,lod,state);
    const material=new T.MeshStandardMaterial({
      name:role,color:bare?'#c3b19b':'#ffffff',
      side:['feather','featherDark'].includes(role)?T.DoubleSide:T.FrontSide,
      ...painted,roughness:bare?.84:1,metalness:bare?0:1,
      normalScale:new T.Vector2(.48,.48),aoMapIntensity:.78,
      userData:{hueChannel:dyeRoles.has(role)?'baseColor':null}
    });
    const mesh=new T.Mesh(g,material);
    mesh.name=role;
    return mesh;
  })));
  return group;
}

export function recolor(group,color) {
  let changed=0;
  group.traverse(mesh=>{
    if(!mesh.isMesh||!mesh.material.userData.hueChannel)return;
    const before=mesh.material;
    // These role names are all classified as the detail family.
    const [dyed]=applyComponentHue(mesh,'detail',color);
    if(!dyed||dyed.map===before.map)throw Error('Hue albedo did not change: '+mesh.name);
    for(const key of ['normalMap','aoMap','roughnessMap','metalnessMap'])
      if(dyed[key]!==before[key])throw Error('Hue changed PBR data: '+key);
    before.dispose();
    changed++;
  });
  return changed;
}
export async function exportGlb(group) {
  return new GLTFExporter().parseAsync(group,{binary:true});
}
