import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { build, exportGlb, file, items, output, recolor } from './model.mjs';

const unit=new T.Vector3(0,1,0), origin=new T.Vector3();
const renderer=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
const scene=new T.Scene();
const key=new T.DirectionalLight('#fff4e5',2.25);
key.position.set(-2,4,5);
scene.add(key,new T.HemisphereLight('#f4f7ff','#8e7460',1.75));
const loader=new GLTFLoader();
const png=canvas=>canvas.toDataURL('image/png').split(',')[1];
const toImage=async (url)=>{
  const image=new Image();
  image.src=url.href;
  await image.decode();
  return image;
};
function sceneFrame(model,direction,up=unit) {
  const view=new T.Vector3(...direction).normalize();
  const right=up.clone().cross(view).normalize();
  const vertical=view.clone().cross(right);
  const point=new T.Vector3();
  let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
  model.traverse(mesh=>{
    if(!mesh.isMesh)return;
    const a=mesh.geometry.attributes.position;
    for(let i=0;i<a.count;i++){
      point.fromBufferAttribute(a,i);
      const x=point.dot(right),y=point.dot(vertical);
      x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
    }
  });
  return {view,up,center:[(x0+x1)/2,(y0+y1)/2],span:[x1-x0,y1-y0]};
}
function camera(frame,w,h,scale) {
  const [x,y]=frame.center;
  const c=new T.OrthographicCamera(x-w/(2*scale),x+w/(2*scale),y+h/(2*scale),y-h/(2*scale),.01,30);
  c.position.copy(frame.view).multiplyScalar(8);
  c.up.copy(frame.up);
  c.lookAt(origin);
  return c;
}
function canvas(width,height,title,note) {
  const c=document.createElement('canvas');
  c.width=width;c.height=height;
  const ctx=c.getContext('2d');
  ctx.fillStyle='#242920';ctx.fillRect(0,0,width,height);
  ctx.fillStyle='#f5e7ce';ctx.font='27px system-ui';ctx.fillText(title,19,37);
  ctx.fillStyle='#c9c4b0';ctx.font='15px system-ui';ctx.fillText(note,19,62);
  return {c,ctx};
}
function panel(ctx,x,y,w,h,label) {
  ctx.fillStyle='#171d17';ctx.fillRect(x,y,w,h);
  ctx.fillStyle='#f5e7ce';ctx.font='17px system-ui';ctx.fillText(label,x+10,y+25);
}
function paint(model,frame,w,h,scale) {
  renderer.setSize(w,h);
  scene.add(model);
  renderer.render(scene,camera(frame,w,h,scale));
  scene.remove(model);
  return renderer.domElement;
}
function crop(image) {
  const cv=document.createElement('canvas');
  cv.width=image.naturalWidth;cv.height=image.naturalHeight;
  const ctx=cv.getContext('2d');ctx.drawImage(image,0,0);
  const {data}=ctx.getImageData(0,0,cv.width,cv.height);
  let left=cv.width,top=cv.height,right=0,bottom=0;
  for(let y=0;y<cv.height;y++)for(let x=0;x<cv.width;x++){
    if(data[4*(y*cv.width+x)+3]<32)continue;
    left=Math.min(left,x);top=Math.min(top,y);
    right=Math.max(right,x+1);bottom=Math.max(bottom,y+1);
  }
  return [left,top,right-left,bottom-top];
}
function screenMatch(target,model,w,h) {
  const a=target.getContext('2d').getImageData(0,0,w,h).data;
  const temp=document.createElement('canvas');temp.width=w;temp.height=h;
  const ctx=temp.getContext('2d');ctx.drawImage(model,0,0);
  const b=ctx.getImageData(0,0,w,h).data;
  let joint=0,union=0,border=false;
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const i=4*(y*w+x)+3;
    const ref=a[i]>=64,mesh=b[i]>=64;
    joint+=ref&&mesh;union+=ref||mesh;
    border||=mesh&&(x===0||y===0||x===w-1||y===h-1);
  }
  return {maskIoU:+(joint/union).toFixed(4),border};
}

export async function review(id,finished) {
  const item=items[id], clay=await build(id,'high','new',true);
  const ref=await toImage(new URL(`references/${id}.png`,output));
  const cropPx=crop(ref);
  const main=sceneFrame(clay,item.camera);
  const width=281,height=341;
  const rasterScale=Math.min((width-38)/cropPx[2],(height-28)/cropPx[3]);
  const objectW=cropPx[2]*rasterScale,objectH=cropPx[3]*rasterScale;
  const scale=Math.min(Math.sqrt((objectW/main.span[0])*(objectH/main.span[1])),
    (width-24)/main.span[0],(height-18)/main.span[1]);
  const stencil=document.createElement('canvas');stencil.width=width;stencil.height=height;
  stencil.getContext('2d').drawImage(ref,...cropPx,(width-objectW)/2,(height-objectH)/2,objectW,objectH);
  const labels=finished?['用户高清图','高模 · 陈旧','高模 · 崭新']:['用户高清图','高模 · 素模','低模 · 素模'];
  const variants=finished?await Promise.all(['aged','new'].map(state=>loader.loadAsync(file(id,'high',state).href).then(x=>x.scene))):
    [clay,await build(id,'low','new',true)];
  const {c,ctx}=canvas(3*(width+10)+25,height+143,`${id} · ${item.name}`,finished?'附件与成品共用构图，两个成品共用投影、比例和灯位':'同一比例和投影核对附件与两档素模的轮廓');
  const scores=[];
  for(let i=0;i<labels.length;i++){
    const x=16+i*(width+10);
    panel(ctx,x,82,width,height+50,labels[i]);
    if(i===0){ctx.drawImage(stencil,x,117);continue;}
    const rendered=paint(variants[i-1],main,width,height,scale);
    ctx.drawImage(rendered,x,117);
    scores.push(screenMatch(stencil,rendered,width,height));
  }
  const comparison=png(c);
  if(finished)return {comparison,scores};
  let span=0;
  const poses=[[[0,0,1],unit],[[1,0,0],unit],[[0,1,0],new T.Vector3(0,0,-1)],[[0,-1,0],new T.Vector3(0,0,1)]];
  const orthos=poses.map(([direction,up])=>sceneFrame(clay,direction,up));
  for(const f of orthos)span=Math.max(span,...f.span);
  const shared=190/span;
  const card=canvas(492,591,`${id} · 素模四视图`,`${item.pivot}为原点，四面共用米制比例`);
  for(const [i,f] of orthos.entries()){
    const x=15+i%2*234,y=82+Math.floor(i/2)*242;
    panel(card.ctx,x,y,225,235,['正视','侧视','顶视','底视'][i]);
    card.ctx.drawImage(paint(clay,{...f,center:orthos[i].center},225,200,shared),x,y+31);
  }
  const toMeters=p=>+(p.toFixed(5));
  const meshes=variants.map(model=>{
    model.updateMatrixWorld(true);
    const b=new T.Box3().setFromObject(model);
    return {bounds:[b.min,b.max].map(x=>x.toArray().map(toMeters)),
      triangles:model.children.reduce((total,m)=>total+m.geometry.attributes.position.count/3,0),
      roles:model.children.map(m=>m.name)};
  });
  return {comparison,scores,views:png(card.c),meshes,projection:{direction:item.camera,centerM:main.center,displayPixelsPerMeter:scale,cropPx}};
}

export async function exported(id,lod,state) {
  const model=await build(id,lod,state);
  const bytes=await exportGlb(model);
  const token=recolor(model,'#517faf');
  if(!token)throw Error('Missing Hue targets');
  return new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve({base64:reader.result.split(',')[1],hueRoles:token});
    reader.onerror=reject;
    reader.readAsDataURL(new Blob([bytes]));
  });
}
