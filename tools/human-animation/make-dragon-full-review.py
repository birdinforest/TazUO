"""Create synchronized local comparisons for the dragon candidate."""

import json
import struct

from PIL import Image, ImageDraw, ImageFont

PAGE = """<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>0x003D 龙 · 动画评审</title>
<style>
:root {color-scheme:dark;font-family:system-ui,sans-serif;background:#182028;color:#e7edef}
main{max-width:1400px;margin:32px auto;padding:0 20px}
h1{font-size:30px;margin:0 0 18px} .controls{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-bottom:14px}
label{display:flex;align-items:center;gap:6px} button,select{font:inherit;padding:6px 8px}
figure{margin:0} .names{display:grid;grid-template-columns:repeat(3,1fr);text-align:center}
canvas{display:block;width:100%;height:auto;border-radius:8px}
nav{margin:16px 0} a{color:#a1d6fe}
</style>
<main>
<h1>0x003D 龙 · 动画评审</h1>
<div class="controls">
<label>动作 <select id="action"></select></label>
<label>方向槽 <select id="direction"></select></label>
<label>调色 <select id="hue"><option value="0">底色</option><option value="1">Hue 2944</option></select></label>
<label>背景 <select id="backdrop"><option value="#252f3a">深色</option><option value="#c8d0d4">浅色</option></select></label>
<label>速度 <select id="speed"><option value="100">100 ms / 帧</option><option value="200">200 ms / 帧</option><option value="400">400 ms / 帧</option></select></label>
</div>
<div class="controls"><button id="play">暂停</button><label>帧 <input type="range" id="index" min="0" value="0"></label><output id="counter"></output></div>
<figure><div class="names"><span>原版源帧</span><span>第三版</span><span>高清候选</span></div><canvas id="review" aria-label="三版同步对照"></canvas></figure>
<nav>动作速度用于离线比较。左右三列共享同一逻辑锚点。</nav>
</main>
<script>
const data = __SEQUENCES__;
const $ = id => document.getElementById(id);
const canvas=$('review'), ctx=canvas.getContext('2d'), cache=new Map();
let current, playing=true, last=0, frame=0, ticket=0;
for(const s of data) if(![...$('action').options].some(o=>+o.value===s.group))
  $('action').add(new Option(s.name+' · '+String(s.group).padStart(2,'0'),s.group));
function load(path){
  if(!cache.has(path)){
    const im=new Image();
    cache.set(path,new Promise((resolve,reject)=>{
      im.onload=()=>resolve(im); im.onerror=()=>reject(new Error(path)); im.src=path;
    }));
  }
  return cache.get(path);
}
function selection(){
  const selected=+($('direction').value || '2');
  $('direction').replaceChildren();
  for(const s of data.filter(s=>s.group===+$('action').value))
    $('direction').add(new Option(String(s.direction),s.direction));
  if([...$('direction').options].some(o=>+o.value===selected)) $('direction').value=selected;
  current=data.find(s=>s.group===+$('action').value&&s.direction===+$('direction').value);
  const minX=Math.min(...current.frames.map(f=>-f.center[0]))-11;
  const minY=Math.min(...current.frames.map(f=>-f.center[1]-f.size[1]))-11;
  const maxX=Math.max(...current.frames.map(f=>f.size[0]-f.center[0]))+11;
  const maxY=Math.max(...current.frames.map(f=>-f.center[1]))+11;
  current.origin=[minX,minY];
  current.cell=[2*(maxX-minX),2*(maxY-minY)];
  canvas.width=3*current.cell[0]; canvas.height=current.cell[1];
  $('index').max=current.frames.length-1;frame=0;last=0;
  for(const f of current.frames) for(const src of f.images) load(src).catch(()=>{});
  draw();
}
async function draw(){
  const s=current,num=frame,k=++ticket, entry=s.frames[num];
  $('index').value=num; $('counter').value=(num+1)+' / '+s.frames.length;
  try{
    const dyed=$('hue').value==='1';
    const images=await Promise.all((dyed?[entry.hueImage]:entry.images).map(load));if(k!==ticket)return;
    ctx.fillStyle=$('backdrop').value;ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.imageSmoothingEnabled=false;
    const x=(-entry.center[0]-s.origin[0])*2, y=(-entry.center[1]-entry.size[1]-s.origin[1])*2;
    images.forEach((im,index)=>{
      if(dyed){
        const w=im.width/3;
        for(let col=0;col<3;col++)
          ctx.drawImage(im,col*w,0,w,im.height,x+col*s.cell[0],y,w,im.height);
      }else{
        ctx.drawImage(im,x+index*s.cell[0],y,entry.size[0]*2,entry.size[1]*2);
      }
    });
  }catch(e){if(k===ticket)$('counter').value='无法读取 '+e.message;}
}
$('action').onchange=selection; $('direction').onchange=selection;
$('hue').onchange=draw; $('backdrop').onchange=draw;
$('index').oninput=()=>{playing=false; $('play').textContent='播放'; frame=+$('index').value;draw();};
$('play').onclick=()=>{playing=!playing;$('play').textContent=playing?'暂停':'播放';last=0;};
selection();
function tick(time){
  if(playing&&current.frames.length>1){
    if(!last)last=time;
    if(time-last>=+$('speed').value){last=time;frame=(frame+1)%current.frames.length;draw();}
  }
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
</script>
</html>
"""


def palette_from(hues):
    h=2944-1
    values=struct.unpack_from("<32H",hues,(h//8)*708+4+(h%8)*88)
    return [[(c>>shift&31)*255//31 for shift in (10,5,0)] for c in values]


def gif(out, sequence, palate, path, *, baseline_label="Revision 3"):
    frames=sequence["frames"]
    left=min(-f["center"][0] for f in frames)-9
    top=min(-f["center"][1]-f["size"][1] for f in frames)-9
    right=max(f["size"][0]-f["center"][0] for f in frames)+9
    bottom=max(-f["center"][1] for f in frames)+9
    cell=(right-left)*2
    font=ImageFont.load_default()
    motion=[]
    for entry in frames:
        sheet=Image.new("RGBA",(cell*3,(bottom-top)*2+34),"#252f3a")
        draw=ImageDraw.Draw(sheet)
        for col,p in enumerate(entry["images"]):
            with Image.open(out/p) as f:
                im=f.convert("RGBA")
            if palate is not None:
                alpha=im.getchannel("A")
                red=im.getchannel("R")
                rgb=[red.point([palate[v>>3][c] for v in range(256)]) for c in range(3)]
                im=Image.merge("RGBA",(*rgb,alpha))
            if col==0:
                im=im.resize((2*im.width,2*im.height),Image.Resampling.NEAREST)
            x=(-entry["center"][0]-left)*2+col*cell
            y=(-entry["center"][1]-entry["size"][1]-top)*2+18
            sheet.alpha_composite(im,(x,y))
            draw.text((col*cell+9,3),("Original",baseline_label,"HD review")[col],fill="white",font=font)
        tint = "Hue 2944" if palate is not None else "Base color"
        draw.text((9,sheet.height-13),f"{tint}  |  group {sequence['group']:02} / slot {sequence['direction']}  |  frame {entry['frame']:02}",fill="white",font=font)
        motion.append(sheet.convert("RGB"))
    motion[0].save(path,save_all=True,append_images=motion[1:],duration=100,loop=0)


def write_previews(out,sequences,hues_path,groups=None, *, title=None,
                   representatives=None, gif_hue=True, default_direction=2,
                   baseline_label="Revision 3", baseline_page_label="第三版"):
    palette=palette_from(hues_path.read_bytes())
    tint=out/"previews/hue-2944"
    tint.mkdir(parents=True,exist_ok=True)
    channel_luts=[[palette[v>>3][c] for v in range(256)] for c in range(3)]
    for sequence in sequences:
        for frame in sequence["frames"]:
            file=tint/f"{sequence['group']:02}-{sequence['direction']}-{frame['frame']:02}.webp"
            frame["hueImage"]=file.relative_to(out).as_posix()
            if groups is not None and sequence["group"] not in groups and file.is_file():
                continue
            w,h=(2*v for v in frame["size"])
            strip=Image.new("RGBA",(w*3,h))
            for i,path in enumerate(frame["images"]):
                with Image.open(out/path) as image:
                    sprite=image.convert("RGBA")
                if i==0:
                    sprite=sprite.resize((w,h),Image.Resampling.NEAREST)
                red=sprite.getchannel("R")
                channels=[red.point(lut) for lut in channel_luts]
                strip.paste(Image.merge("RGBA",(*channels,sprite.getchannel("A"))),(i*w,0))
            strip.save(file,lossless=True,method=0)
    page = PAGE
    if title:
        page = page.replace("0x003D 龙 · 动画评审", title)
    page = page.replace(">第三版<", f">{baseline_page_label}<")
    page = page.replace("value || '2'",f"value || '{default_direction}'")
    (out/"review.html").write_text(page.replace("__SEQUENCES__",json.dumps(sequences,ensure_ascii=False)))
    if representatives is None:
        representatives={(0,0):"walk-front",(0,3):"walk-quarter-back",(6,2):"attack-side",
                         (19,2):"flight-side",(19,4):"flight-back",(2,1):"falling-front-quarter",
                         (21,2):"aerial-fall-side"}
    previews=out/"previews"
    previews.mkdir(exist_ok=True)
    for s in sequences:
        name=representatives.get((s["group"],s["direction"]))
        if name and (groups is None or s["group"] in groups):
            gif(out,s,palette if gif_hue else None,previews/f"{name}.gif",baseline_label=baseline_label)
