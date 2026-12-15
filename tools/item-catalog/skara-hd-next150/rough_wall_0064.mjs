import { writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import * as THREE from '../../house-3d/node_modules/three/build/three.module.js';
import { RoundedBoxGeometry } from '../../house-3d/node_modules/three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { ConvexGeometry } from '../../house-3d/node_modules/three/examples/jsm/geometries/ConvexGeometry.js';
import { GLTFExporter } from '../../house-3d/node_modules/three/examples/jsm/exporters/GLTFExporter.js';

globalThis.FileReader = class {
  readAsArrayBuffer(blob) {
    blob.arrayBuffer().then(result => {
      this.result = result;
      this.onloadend?.();
    });
  }
};

const cuts = [[-.58,-.19,.16,.58],[-.58,-.36,-.03,.31,.58],[-.58,-.12,.19,.58]];
const levels = [0,.266,.582,.89];
const depth = .347;
const axisX = .58;

function chipStone(w,h,d,seed,high) {
  const bevel = .022+.015*(.5+.5*Math.sin(seed*8.73));
  const blank = new RoundedBoxGeometry(w,h,d,high?2:1,bevel);
  const pos = blank.attributes.position;
  const points = new Map();
  for (let i=0;i<pos.count;i++) {
    const x=pos.getX(i), y=pos.getY(i), z=pos.getZ(i);
    const dx=2*x/w, dy=2*y/h, dz=2*z/d;
    const face = (a,b) => Math.max(0,1-Math.abs(a))*Math.max(0,1-Math.abs(b));
    const wave = Math.sin(x*46+y*36+z*31+seed)*.54 + Math.sin(x*19-y*29+z*41+seed*.78)*.46;
    const chipped = Math.max(0,Math.sin(dx*7+dy*6+dz*5+seed*.8));
    // Retract arrises to different depths without expanding the tile envelope.
    const move = (v,a,b) => v*(1-(.028+.09*chipped)*(1-face(a,b)));
    const crag = (a,b) => (high?.032:.019)*wave*face(a,b);
    const point=new THREE.Vector3(
      THREE.MathUtils.clamp(move(x,dy,dz)+crag(dy,dz),-w/2,w/2),
      THREE.MathUtils.clamp(move(y,dx,dz)+crag(dx,dz),-h/2,h/2),
      THREE.MathUtils.clamp(move(z,dx,dy)+crag(dx,dy),-d/2,d/2));
    points.set(point.toArray().map(n=>Math.round(n*1000000)).join('/'),point);
  }
  blank.dispose();
  // Rebuild a closed convex stone from the chipped edge points. Moving
  // triangles in place can flip thin bevel triangles at acute corners.
  const g=new ConvexGeometry([...points.values()]);
  g.computeBoundingBox();
  const size=g.boundingBox.getSize(new THREE.Vector3());
  const center=g.boundingBox.getCenter(new THREE.Vector3());
  // Reapply the designed contact bounds after hand-set relief.
  g.translate(-center.x,-center.y,-center.z);
  g.scale(w/size.x,h/size.y,d/size.z);
  const xyz=g.attributes.position,n=g.attributes.normal;
  const uv=[];
  for(let i=0;i<xyz.count;i++){
    const nx=Math.abs(n.getX(i)),ny=Math.abs(n.getY(i)),nz=Math.abs(n.getZ(i));
    const u=nx>ny&&nx>nz?xyz.getZ(i)/d:xyz.getX(i)/w;
    const v=ny>nx&&ny>nz?xyz.getZ(i)/d:xyz.getY(i)/h;
    uv.push((seed%4+.5+.90*u)/4,.5+.88*v);
  }
  g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  return g;
}

function model(lod) {
  const high=lod==='high';
  const group=new THREE.Group();
  group.name='0x0064 rough-hewn stone wall';
  group.userData={graphic:'0064',version:'0064-rough-masonry-v1',lod,pivotM:[0,0,0],axes:['z'],heightZ:5};
  const stone=new THREE.MeshStandardMaterial({name:'Rough-hewn stone',metalness:1,roughness:1});
  stone.userData={atlas:'rough-ashlar',hueChannel:'baseColor',uvGroup:'mineral'};
  const mortar=new THREE.MeshStandardMaterial({name:'Recessed joints',color:'#4a463a',roughness:.94});
  const core=new THREE.Mesh(new THREE.BoxGeometry(depth*.72,.847,1.145).toNonIndexed(),mortar);
  core.position.set(axisX,.431,0);
  group.add(core);
  for(let r=0;r<cuts.length;r++){
    const row=cuts[r];
    const lower=levels[r]+(r?.008:0);
    const upper=levels[r+1]-(r===cuts.length-1?0:.009);
    for(let c=0;c<row.length-1;c++){
      const left=row[c]+(c?.009:0),right=row[c+1]-(c===row.length-2?0:.009);
      const seed=100+r*13+c*7;
      const d=depth*(c===0||c===row.length-2?1:.96+.025*Math.sin(seed));
      const g=chipStone(right-left,upper-lower,d,seed,high).rotateY(-Math.PI/2);
      const mesh=new THREE.Mesh(g,stone);
      mesh.name=`Course ${r+1} stone ${c+1}`;
      mesh.position.set(axisX,(lower+upper)/2,(left+right)/2);
      group.add(mesh);
    }
  }
  return group;
}

for(const lod of ['high','low']) {
  const node=model(lod);
  const result=await new GLTFExporter().parseAsync(node,{binary:true});
  await writeFile(join(process.argv[2],`0064-${lod}.glb`),Buffer.from(result));
}
