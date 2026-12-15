import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { applyComponentHue } from '../../house-3d/component-hue.mjs';

export const output = new URL('../../../art/item/001a-0023-orthographic-v2/', import.meta.url);
export const spec = fetch(new URL('design.json', import.meta.url)).then(response => {
  if (!response.ok) throw new Error('无法读取石墙设计参数。');
  return response.json();
});
const loader = new THREE.TextureLoader();
const cache = new Map();
const labels = { stone: 'Weathered rubble stone', dressing: 'Dressed window stone', oak: 'Oak bond timber' };

function maps(graphic, lod, condition, role) {
  const stem = `textures/${graphic}/${lod}/${role}-${condition}`;
  if (!cache.has(stem)) {
    cache.set(stem, Promise.all(['albedo', 'normal', 'orm'].map(channel =>
      loader.loadAsync(new URL(`${stem}-${channel}.png`, output).href))).then(([map, normalMap, orm]) => {
      map.colorSpace = THREE.SRGBColorSpace;
      for (const texture of [map, normalMap, orm]) texture.anisotropy = 8;
      return { map, normalMap, aoMap: orm, roughnessMap: orm, metalnessMap: orm };
    }).catch(error => {
      cache.delete(stem);
      throw error;
    }));
  }
  return cache.get(stem);
}

async function finish(graphic, role, lod, condition, bare) {
  if (role === 'mortar') {
    return new THREE.MeshStandardMaterial({
      name: 'Recessed lime joints', color: bare ? '#605b52' : condition === 'aged' ? '#4a463a' : '#625a4b', roughness: .96,
    });
  }
  const textures = bare ? null : await maps(graphic, lod, condition, role);
  const relief = condition === 'aged' ? .71 : .50;
  return new THREE.MeshStandardMaterial({
    name: labels[role], color: bare ? { stone: '#a49f93', dressing: '#c2baaa', oak: '#947b65' }[role] : '#ffffff',
    ...textures, roughness: textures ? 1 : .88, metalness: textures ? 1 : 0,
    normalScale: new THREE.Vector2(relief, relief),
    userData: { uvGroup: role === 'oak' ? 'wood' : 'mineral', hueChannel: 'baseColor', condition },
  });
}

function lowStone(w, h, d, bevel) {
  const x = w / 2, y = h / 2;
  const points = [[-x + bevel, -y], [x - bevel * .76, -y], [x, -y + bevel * .78],
    [x, y - bevel], [x - bevel * .82, y], [-x + bevel * .67, y], [-x, y - bevel], [-x, -y + bevel]];
  const shape = new THREE.Shape(points.map(([u, v]) => new THREE.Vector2(u, v)));
  return new THREE.ExtrudeGeometry(shape, { depth: d, bevelEnabled: false }).translate(0, 0, -d / 2);
}

function addBlock(parts, dimensions, center, role, axis, half, high, seed) {
  const [w, h, d] = dimensions;
  const solid = role === 'mortar';
  const bevel = Math.min(w*.18, h*.18, d*.17, role === 'oak' ? .013 : .036 + (seed % 5)*.006);
  const geometry = solid ? new THREE.BoxGeometry(w, h, d).toNonIndexed() : high ?
    new RoundedBoxGeometry(w, h, d, 1, bevel) : lowStone(w, h, d, bevel*.81);
  const { position, normal } = geometry.attributes;
  const p = new THREE.Vector3(), n = new THREE.Vector3();
  const data = parts[role], band = role === 'stone' ? seed % 4 : 0;
  const bands = role === 'stone' ? 4 : 1;
  for (let i = 0; i < position.count; i++) {
    p.fromBufferAttribute(position, i);
    n.fromBufferAttribute(normal, i);
    const [x, y, z] = p;
    const nx = Math.abs(n.x), ny = Math.abs(n.y), nz = Math.abs(n.z);
    const u = nx > nz && nx > ny ? z/d : x/w;
    const v = ny > nz && ny > nx ? z/d : y/h;
    data.uv.push((band+.5+u*.93)/bands, .5+v*.94);
    if (role !== 'oak' && !solid && high) {
      // Slightly irregular face planes. Contact extrema remain fixed.
      const wave = Math.sin(x*29 + y*23 + z*31 + seed*.61);
      p.x += (1 - Math.abs(2*x/w))*wave*.008;
      p.y += (1 - Math.abs(2*y/h))*wave*.010;
      p.z += (1 - Math.abs(2*z/d))*wave*.012;
    }
    p.add(center);
    if (axis === 'x') p.z += half;
    if (axis === 'z') {
      p.set(half - p.z, p.y, p.x);
      n.set(-n.z, n.y, n.x);
    }
    data.position.push(...p);
    data.normal.push(...n);
  }
  geometry.dispose();
}

function buildStructure(parts, design, item, high, seed) {
  const half = design.tileM/2;
  const depth = item.depth;
  const timberWidth = .175;
  const aperture = design.windowM;
  const course = design.courseHeightsM;
  const holeMin = -aperture.halfWidth, holeMax = aperture.halfWidth;
  function onAxis(axis, x0, x1, y0, y1, thick, role, index, setback = 0) {
    if (x1 - x0 < .005 || y1 - y0 < .005) return;
    addBlock(parts, [x1-x0,y1-y0,thick], new THREE.Vector3((x0+x1)/2,(y0+y1)/2,setback),
      role, axis, half, high, index);
  }

  for (const axis of item.axes) {
    const a = -half + (item.end === -1 ? timberWidth/2 : 0);
    const b = half - (item.end === 1 ? timberWidth/2 : 0);
    const correctAxis = axis === 'x' ? 1 : 0;
    const coreEnd = item.corner ? half - depth*.24 : b;
    // The recessed core bridges the joints without sharing a face with the stones or reveal.
    const mortar = (lo, hi, y0, y1) => onAxis(axis,lo+.003,hi-.003,y0+.003,y1-.003,depth*.74,'mortar',0);
    if (item.window) {
      mortar(a,b,0,aperture.bottom-.014);
      mortar(a,b,aperture.top+.012,design.heightM-.017);
      mortar(a,holeMin,aperture.bottom-.014,aperture.top+.012);
      mortar(holeMax,b,aperture.bottom-.014,aperture.top+.012);
    } else mortar(a,coreEnd,0,design.heightM-.017);
    let y = 0;
    for (const [r, height] of course.entries()) {
      const top = y + height;
      const end = item.corner ? b - (r % 2 === correctAxis ? .322 : depth*.48) : b;
      const lo = r === 0 ? 0 : y + .013;
      const hi = r === course.length-1 ? design.heightM : top-.010;
      const selector = (seed + r*3 + correctAxis) % 4;
      const blocks = (s, t, force) => {
        const splits = force ? [0,1] : [
          [0,.405,1], [0,.235,.694,1], [0,.576,1], [0,.335,.805,1],
        ][selector];
        for (let j=0;j<splits.length-1;j++) {
          const u = s+(t-s)*splits[j]+(j===0?0:.014);
          const v = s+(t-s)*splits[j+1]-(j===splits.length-2?0:.013);
          const index = seed+r*13+j*7+correctAxis;
          onAxis(axis,u,v,lo,hi,depth*[.99,1,.93,.96][index%4],'stone',index,
            j % 2 === 0 ? .003 : -.002);
        }
      };
      if (item.window && y >= aperture.bottom-.001 && top <= aperture.top+.001) {
        const trim = aperture.jamb + (r%2 ? -.016 : .029);
        blocks(a,holeMin-trim-.012,true);
        blocks(holeMax+trim+.012,end,true);
        onAxis(axis,holeMin-trim,holeMin,lo,hi,depth+.018,'dressing',seed+r);
        onAxis(axis,holeMax,holeMax+trim,lo,hi,depth+.018,'dressing',seed+r);
      } else if (item.window && r === 2) {
        const limit = aperture.halfWidth + .080;
        blocks(a,-limit-.012,true);
        blocks(limit+.012,end,true);
        onAxis(axis,-limit,limit,lo,hi,depth+.049,'dressing',seed+r);
      } else blocks(a,end,false);
      y = top;
    }
    if (item.end) onAxis(axis,item.end*half-timberWidth/2,item.end*half+timberWidth/2,
      0,design.heightM,depth+.045,'oak',seed);
  }

  if (item.corner || item.pier) {
    const pierWidth = item.pier ? depth*.81 : depth*.73;
    addBlock(parts,[pierWidth,design.heightM-.017,pierWidth],new THREE.Vector3(half,(design.heightM-.017)/2,half),
      'mortar',null,half,high,0);
    let y = 0;
    for (const [r,h] of course.entries()) {
      const ix = item.corner ? r%2 === 1 ? .322 : depth*.48 : depth/2*[1,.93,1.03,.96][r%4];
      const iz = item.corner ? r%2 === 0 ? .322 : depth*.48 : depth/2*[.98,1.02,.93,1][r%4];
      const outX = item.corner ? depth*.51 : ix, outZ = item.corner ? depth*.51 : iz;
      const y0 = r===0 ? 0 : y+.011, y1 = r===course.length-1 ? design.heightM : y+h-.011;
      addBlock(parts,[ix+outX,y1-y0,iz+outZ],new THREE.Vector3(half+(outX-ix)/2,(y0+y1)/2,half+(outZ-iz)/2),
        'stone',null,half,high,seed+r*9);
      y += h;
    }
  }
}

export async function build(graphic,lod='high',condition='aged',{bare=false,hue=''}={}) {
  const design = await spec;
  const item = design.items[graphic];
  if (!item || !['high','low'].includes(lod) || !['aged','new'].includes(condition)) throw new Error('无效的构件或材质版本。');
  const parts = Object.fromEntries(['stone','dressing','oak','mortar'].map(role=>[role,{position:[],normal:[],uv:[]}]));
  buildStructure(parts,design,item,lod==='high',Number.parseInt(graphic,16));
  const meshes = await Promise.all(Object.entries(parts).filter(([,data])=>data.position.length).map(async ([role,buffers])=>{
    const material = await finish(graphic,role,lod,condition,bare);
    const geometry = new THREE.BufferGeometry();
    for (const [attr,values] of Object.entries(buffers)) geometry.setAttribute(attr,new THREE.Float32BufferAttribute(values,attr==='uv'?2:3));
    const mesh = new THREE.Mesh(geometry,material);
    mesh.name=role;
    return mesh;
  }));
  const model = new THREE.Group();
  model.name = `0x${graphic} · ${item.label}`;
  model.add(...meshes);
  model.userData = {graphic,lod,condition,version:design.version,hue:hue||null,pivotM:[0,0,0],
    heightZ:20,heightM:design.heightM,axes:item.axes,tileM:design.tileM};
  if (!bare && hue) {
    const previous = meshes.map(mesh=>mesh.material);
    for (const family of ['stone','wood']) applyComponentHue(model,family,hue);
    previous.forEach((mat,i)=>{ if (mat !== meshes[i].material) mat.dispose(); });
  }
  return model;
}

export function release(model) {
  for (const mesh of model.children) {
    mesh.geometry.dispose();
    mesh.material.dispose();
  }
}

export async function exportModel(graphic,lod,condition,hue) {
  const model = await build(graphic,lod,condition,{hue});
  try { return await new GLTFExporter().parseAsync(model,{binary:true}); }
  finally { release(model); }
}
