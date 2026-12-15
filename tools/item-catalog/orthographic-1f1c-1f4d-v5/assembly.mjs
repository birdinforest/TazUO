import * as THREE from 'three';
import { modelCamera } from '../../house-3d/map-building.mjs';
import { build, release, output, spec } from './model.mjs';

function fabricEdge(record, axis, plane){
  const heights=new Map(), point=new THREE.Vector3();
  for(let i=0;i<record.fabric.count;i++){
    point.fromBufferAttribute(record.fabric,i).add(record.offset);
    if(Math.abs(point.getComponent(axis)-plane)>1e-5)continue;
    const position=Math.round(point.getComponent(2-axis)*1e6);
    heights.set(position,Math.max(heights.get(position)??-Infinity,point.y));
  }
  return heights;
}

export async function assembly(placements){
  const design=await spec;
  const [originX,originY,originZ]=placements[0].xyz;
  const frame={width:230,height:220,left:115,top:141};
  const {width,height,left,top}=frame;
  const canvas=document.createElement('canvas');
  canvas.width=width*3;canvas.height=height+63;
  const ctx=canvas.getContext('2d');
  ctx.fillStyle='#22302a';ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.font='17px system-ui';ctx.fillStyle='#f3ead5';
  ['地图原图','高模 · 素模','低模 · 素模'].forEach((label,col)=>ctx.fillText(label,col*width+16,25));
  ctx.imageSmoothingEnabled=false;
  const meshes={};
  for(const {id,xyz:[x,y,z]} of placements){
    const item=design.items[id],u=left+22*(x-originX-y+originY),v=top+22*(x-originX+y-originY)-4*(z-originZ);
    const image=new Image();image.src=new URL(`source/${id}.png`,output).href;
    await image.decode();
    ctx.drawImage(image,u-item.foot[0],32+v-item.foot[1]);
  }
  const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
  renderer.setSize(width,height);
  const scene=new THREE.Scene();
  const key=new THREE.DirectionalLight('#fff3df',1.9);key.position.set(-3,5,5);
  scene.add(key,new THREE.HemisphereLight('#eeeade','#705745',1.65));
  const camera=modelCamera(width,height,width/2-left,height/2-top);
  for(const [idx,lod] of ['high','low'].entries()){
    const records=[];
    meshes[lod]=records;
    for(const {id,xyz:[x,y,z]} of placements){
      const model=await build(id,lod,'new',{bare:true});
      model.position.set((x-originX)*1.16,(z-originZ)*.126,(y-originY)*1.16);
      scene.add(model);
      const bounds=new THREE.Box3().setFromObject(model);
      const fabric=model.getObjectByName('bedcloth').geometry.attributes.position;
      records.push({id,min:bounds.min.toArray(),max:bounds.max.toArray(),model,fabric,offset:model.position.clone()});
    }
    renderer.render(scene,camera);ctx.drawImage(renderer.domElement,(idx+1)*width,32);
    for(const row of records){scene.remove(row.model);release(row.model);delete row.model;}
  }
  ctx.fillStyle='#e3dfcf';ctx.font='13px system-ui';ctx.fillText(placements.map(({id,xyz})=>`0x${id} (${xyz.join(', ')})`).join('   '),16,canvas.height-12);
  renderer.dispose();renderer.forceContextLoss();
  const joins=[];
  for(const [tier,records] of Object.entries(meshes)){
    for(const [i,first] of placements.entries())for(let j=i+1;j<placements.length;j++){
      const second=placements[j], d=second.xyz.slice(0,2).map((v,k)=>v-first.xyz[k]);
      if(Math.abs(d[0])+Math.abs(d[1])!==1)continue;
      const dir=d[0]||d[1], axis=d[0]?0:2;
      const near=records[dir>0?i:j],far=records[dir>0?j:i];
      const heightsNear=fabricEdge(near,axis,near.max[axis]),heightsFar=fabricEdge(far,axis,far.min[axis]);
      const heights=[...heightsNear.keys()].filter(point=>heightsFar.has(point));
      if(!heights.length)throw Error('No matched fabric edge vertices for '+near.id+' and '+far.id);
      joins.push({lod:tier,parts:[near.id,far.id],axis:axis===0?'x':'z',
        signedBoundsGapMm:+((far.min[axis]-near.max[axis])*1000).toFixed(2),
        topDeltaMm:+((far.max[1]-near.max[1])*1000).toFixed(2),
        sharedFabricEdgeSamples:heights.length,
        maxFabricEdgeHeightDeltaMm:+(1000*Math.max(...heights.map(point=>
          Math.abs(heightsNear.get(point)-heightsFar.get(point))))).toFixed(3)});
    }
  }
  return {frame, placements, joins, note:'Bounds gap applies to the adjacent axis. Top delta measures the highest folds anywhere in each piece. Fabric edge delta compares matched vertices on the actual join.',
    png:canvas.toDataURL('image/png').split(',')[1]};
}
