"""Build offline original/4x comparisons and an all-action preview page."""

from __future__ import annotations

import json
import struct
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x13FF-native-4x-v2"
SOURCE = ROOT / "art/human-animation/equipment-0x201D-0x1718-0x13FF-v1/source"
REVIEW = WORK / "review"
COLOR = (35, 45, 57, 255)
HUES = ROOT.parent / "UO-Memento/Client/Data Files/hues.mul"


def hue_palette() -> list[list[int]]:
    index = 2944 - 1
    colors = struct.unpack_from("<32H", HUES.read_bytes(),
                                (index // 8) * 708 + 4 + (index % 8) * 88)
    return [[(color >> shift & 31) * 255 // 31 for shift in (10, 5, 0)]
            for color in colors]


def tint(image: Image.Image, palette: list[list[int]]) -> Image.Image:
    red = image.getchannel("R")
    channels = [red.point([palette[value // 8][channel] for value in range(256)])
                for channel in range(3)]
    return Image.merge("RGBA", (*channels, image.getchannel("A")))


def compose(frame: dict, panel_width: int = 320, panel_height: int = 220,
            background: tuple[int, int, int, int] = COLOR,
            palette: list[list[int]] | None = None) -> Image.Image:
    page = Image.new("RGBA", (panel_width * 2, panel_height), background)
    draw = ImageDraw.Draw(page)
    label_color = "#23303d" if background[0] > 150 else "white"
    draw.text((8, 7), "Original", fill=label_color)
    draw.text((panel_width + 8, 7), "Native painted 4x", fill=label_color)
    source = Image.open(SOURCE / frame["source"]).convert("RGBA")
    hd = Image.open(WORK / "0x13FF" / frame["4x"]["file"]).convert("RGBA")
    if palette is not None:
        source, hd = tint(source, palette), tint(hd, palette)
    source = source.resize((source.width * 4, source.height * 4), Image.Resampling.NEAREST)
    origin_x, origin_y = 225, 177
    page.alpha_composite(source, (origin_x - frame["centerX"] * 4,
                                  origin_y - source.height - frame["centerY"] * 4))
    page.alpha_composite(hd, (panel_width + origin_x - frame["4x"]["center"][0],
                              origin_y - hd.height - frame["4x"]["center"][1]))
    return page


def make_side(manifest: dict) -> None:
    frames = [frame for frame in manifest["frames"]
              if frame["group"] == 0 and frame["direction"] == 2]
    frames.sort(key=lambda frame: frame["frame"])
    if len(frames) != 10:
        raise ValueError("Side sample is not ten frames")
    images = [compose(frame) for frame in frames]
    images[0].save(REVIEW / "side-original-vs-native-4x.gif", save_all=True,
                   append_images=images[1:], duration=110, loop=0, disposal=2)
    sheet = Image.new("RGBA", (images[0].width, len(images) * images[0].height), COLOR)
    for index, image in enumerate(images):
        sheet.alpha_composite(image, (0, index * image.height))
        ImageDraw.Draw(sheet).text((285, index * image.height + 7),
                                   f"{index:02d}", fill="white")
    sheet.save(REVIEW / "side-original-vs-native-4x-contact.png", optimize=True)
    light = Image.new("RGBA", sheet.size, (238, 241, 244, 255))
    for index, frame in enumerate(frames):
        light.alpha_composite(compose(frame, background=(238, 241, 244, 255)),
                              (0, index * images[0].height))
    light.save(REVIEW / "side-original-vs-native-4x-light.png", optimize=True)
    palette = hue_palette()
    tinted = [compose(frame, palette=palette).convert("RGB") for frame in frames]
    tinted[0].save(REVIEW / "side-hue-2944.gif", save_all=True,
                   append_images=tinted[1:], duration=110, loop=0, disposal=2)


def make_page(manifest: dict) -> None:
    frames = [{"group": frame["group"], "direction": frame["direction"],
               "frame": frame["frame"], "source": frame["source"],
               "sourceWidth": frame["width"], "sourceHeight": frame["height"],
               "sourceCenterX": frame["centerX"], "sourceCenterY": frame["centerY"],
               "hd": frame["4x"]["file"], "hdWidth": frame["4x"]["size"][0],
               "hdHeight": frame["4x"]["size"][1],
               "hdCenterX": frame["4x"]["center"][0],
               "hdCenterY": frame["4x"]["center"][1]}
              for frame in manifest["frames"]]
    data = json.dumps(frames, separators=(",", ":"))
    page = """<!doctype html>
<html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>0x13FF 原版／原生画格 4× 动画对照</title>
<style>
body{font:15px system-ui,sans-serif;margin:0;background:#18202a;color:#eaf0f6}main{max-width:1160px;margin:auto;padding:22px}
h1{font-size:23px;margin:0 0 8px}p{line-height:1.5;color:#bdcbd9}.controls{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:20px 0}
label{display:flex;gap:6px;align-items:center}select,button,input{font:inherit}select,button{padding:6px 9px;background:#2c3948;color:white;border:1px solid #65788d;border-radius:5px}
.panels{display:flex;flex-wrap:wrap;gap:14px}.panel{background:#232d39;border:1px solid #405166;padding:8px}.panel h2{font-size:16px;margin:4px 0 10px}
canvas{display:block;width:480px;height:260px;max-width:100%}body.light{background:#e8edf1;color:#17212d}body.light p{color:#384655}body.light .panel{background:#f3f5f7}
.links a{color:#9ad3ff}.light .links a{color:#075c96}small{color:#9daebf}
</style></head><body><main>
<h1>0x13FF 原版与画格动画帧 4× 对照</h1>
<p>逐姿势透明 RGBA 画格；原生画格调整后一次 alpha 感知 Lanczos 导出。画面以同一逻辑锚点对齐，可切换全部动作组和方向。2× 仅作为兼容回退。</p>
<div class="controls"><label>动作组 <select id="group"></select></label><label>方向 <select id="direction"></select></label>
<button id="toggle">暂停</button><label>帧时长 <input id="duration" type="range" min="60" max="300" value="110" step="10"><output id="durationText">110 ms</output></label>
<button id="background">切换亮底</button><span id="frameInfo"></span></div>
<div class="panels"><div class="panel"><h2>原版 ×4 最近邻显示</h2><canvas id="old" width="480" height="260"></canvas></div>
<div class="panel"><h2>逐画格绘制 · 原生缩至 4×</h2><canvas id="hd" width="480" height="260"></canvas></div></div>
<p class="links"><a href="side-original-vs-native-4x.gif">侧向动态 GIF</a> · <a href="side-original-vs-native-4x-contact.png">深色底逐帧对照</a> · <a href="side-original-vs-native-4x-light.png">亮色底逐帧对照</a> · <a href="side-hue-2944.gif">Hue 2944 动态对照</a> · <a href="../0x13FF/manifest.json">逐帧清单</a></p>
<small>GraphID 0x13FF；客户端运行时 Graphic 0x0273。该页面用于离线审查。</small>
</main><script>
const frames=__FRAMES__;
const groupSelect=document.getElementById('group'),dirSelect=document.getElementById('direction');
const oldCanvas=document.getElementById('old'),hdCanvas=document.getElementById('hd');
const oldCtx=oldCanvas.getContext('2d'),hdCtx=hdCanvas.getContext('2d');
const cache=new Map();let playing=true,index=0,last=0,sequence=[];
function image(path){if(!cache.has(path)){const img=new Image();img.src=path;cache.set(path,img)}return cache.get(path)}
function options(select,values){select.innerHTML='';for(const value of values){let o=document.createElement('option');o.value=value;o.textContent=value;select.appendChild(o)}}
function chooseGroup(){const group=Number(groupSelect.value);options(dirSelect,[...new Set(frames.filter(f=>f.group===group).map(f=>f.direction))]);if(group===0&&[...dirSelect.options].some(x=>x.value==='2'))dirSelect.value='2';chooseDirection()}
function chooseDirection(){sequence=frames.filter(f=>f.group===Number(groupSelect.value)&&f.direction===Number(dirSelect.value)).sort((a,b)=>a.frame-b.frame);index=0;draw()}
function drawOne(ctx,frame,hi){ctx.fillStyle=document.body.classList.contains('light')?'#eef1f4':'#232d39';ctx.fillRect(0,0,480,260);ctx.strokeStyle='#668099';ctx.beginPath();ctx.moveTo(330,0);ctx.lineTo(330,260);ctx.stroke();
 const path=hi?'../0x13FF/'+frame.hd:'../../equipment-0x201D-0x1718-0x13FF-v1/source/'+frame.source;
 const img=image(path);if(!img.complete||!img.naturalWidth){img.onload=draw;return}ctx.imageSmoothingEnabled=false;
 const width=hi?frame.hdWidth:frame.sourceWidth*4,height=hi?frame.hdHeight:frame.sourceHeight*4;
 const cx=hi?frame.hdCenterX:frame.sourceCenterX*4,cy=hi?frame.hdCenterY:frame.sourceCenterY*4;
 ctx.drawImage(img,330-cx,177-height-cy,width,height)}
function draw(){if(!sequence.length)return;const frame=sequence[index%sequence.length];drawOne(oldCtx,frame,false);drawOne(hdCtx,frame,true);document.getElementById('frameInfo').textContent=`第 ${frame.frame} 帧 / 共 ${sequence.length} 帧`}
function tick(t){const duration=Number(document.getElementById('duration').value);if(playing&&t-last>=duration){last=t;index=(index+1)%sequence.length;draw()}requestAnimationFrame(tick)}
groupSelect.onchange=chooseGroup;dirSelect.onchange=chooseDirection;document.getElementById('toggle').onclick=()=>{playing=!playing;document.getElementById('toggle').textContent=playing?'暂停':'播放'};
document.getElementById('duration').oninput=e=>document.getElementById('durationText').textContent=e.target.value+' ms';
document.getElementById('background').onclick=()=>{document.body.classList.toggle('light');draw()};
options(groupSelect,[...new Set(frames.map(f=>f.group))]);groupSelect.value='0';chooseGroup();requestAnimationFrame(tick);
</script></body></html>"""
    (REVIEW / "index.html").write_text(page.replace("__FRAMES__", data))


def main() -> None:
    REVIEW.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((WORK / "0x13FF/manifest.json").read_text())
    make_side(manifest)
    make_page(manifest)
    print("Wrote side GIF, contact sheet and all-action preview page")


if __name__ == "__main__":
    main()
