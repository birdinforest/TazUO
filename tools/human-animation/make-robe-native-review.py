"""Build offline original-versus-native-4x review for every 0x201D sequence."""

from __future__ import annotations

import json
import struct
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x201D-native-4x-v2"
SOURCE = ROOT / "art/human-animation/equipment-0x201D-0x1718-0x13FF-v1/source"
REVIEW = WORK / "review"
HUES = ROOT.parent / "UO-Memento/Client/Data Files/hues.mul"


def hue_2944_palette() -> list[list[int]]:
    index = 2944 - 1
    data = HUES.read_bytes()
    colors = struct.unpack_from("<32H", data,
                                (index // 8) * 708 + 4 + (index % 8) * 88)
    return [[(color >> shift & 31) * 255 // 31 for shift in (10, 5, 0)]
            for color in colors]


def tint(image: Image.Image, palette: list[list[int]]) -> Image.Image:
    red = image.getchannel("R")
    channels = [red.point([palette[value // 8][channel] for value in range(256)])
                for channel in range(3)]
    return Image.merge("RGBA", (*channels, image.getchannel("A")))


def still(frame: dict, palette: list[list[int]] | None = None) -> Image.Image:
    source = Image.open(SOURCE / frame["source"]).convert("RGBA")
    painted = Image.open(WORK / "0x201D" / frame["4x"]["file"]).convert("RGBA")
    if palette is not None:
        source = tint(source, palette)
        painted = tint(painted, palette)
    original = source.resize((source.width * 4, source.height * 4),
                             Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (1100, 540), (32, 40, 49, 255))
    draw = ImageDraw.Draw(canvas)
    name = f"0x201D group {frame['group']:02d} direction {frame['direction']} frame {frame['frame']:02d}"
    draw.text((12, 12), name, fill="white")
    draw.text((12, 35), "Original x4", fill="white")
    draw.text((562, 35), "Native board -> 4x", fill="white")
    canvas.alpha_composite(
        original, (275 - frame["centerX"] * 4,
                   370 - (frame["height"] + frame["centerY"]) * 4))
    size4 = frame["4x"]["size"]
    center4 = frame["4x"]["center"]
    canvas.alpha_composite(
        painted, (825 - center4[0], 370 - size4[1] - center4[1]))
    return canvas.convert("RGB")


def main() -> None:
    REVIEW.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((WORK / "0x201D/manifest.json").read_text())
    sequences = defaultdict(list)
    for frame in manifest["frames"]:
        sequences[(frame["group"], frame["direction"])].append(frame)
    for (group, direction), filename in {
        (0, 0): "walk-front-original-vs-native-4x.gif",
        (0, 2): "walk-side-original-vs-native-4x.gif",
        (27, 0): "split-robe-original-vs-native-4x.gif",
        (29, 4): "combat-original-vs-native-4x.gif",
    }.items():
        frames = [still(frame) for frame in sequences[(group, direction)]]
        frames[0].save(REVIEW / filename, save_all=True,
                       append_images=frames[1:], duration=110, loop=0,
                       optimize=False)
        contact = Image.new("RGB", (2200, 540 * ((len(frames) + 1) // 2)), "white")
        for index, frame in enumerate(frames):
            contact.paste(frame, ((index % 2) * 1100, (index // 2) * 540))
        contact.save(REVIEW / filename.replace(".gif", "-contact.png"))
    palette = hue_2944_palette()
    for (group, direction), filename in {
        (0, 0): "walk-front-hue-2944.gif",
        (0, 2): "walk-side-hue-2944.gif",
    }.items():
        frames = [still(frame, palette) for frame in sequences[(group, direction)]]
        frames[0].save(REVIEW / filename, save_all=True,
                       append_images=frames[1:], duration=110, loop=0,
                       optimize=False)

    packed = [
        {"group": group, "direction": direction,
         "frames": [{"frame": f["frame"], "source": f["source"],
                     "width": f["width"], "height": f["height"],
                     "centerX": f["centerX"], "centerY": f["centerY"],
                     "hd": f["4x"]["file"], "hdSize": f["4x"]["size"],
                     "hdCenter": f["4x"]["center"]}
                    for f in frames]}
        for (group, direction), frames in sorted(sequences.items())
    ]
    data = json.dumps(packed, ensure_ascii=False, separators=(",", ":"))
    html = """<!doctype html><html lang="zh"><meta charset="utf-8">
<title>0x201D 原版／画格动画帧对照</title>
<style>
body{margin:0;background:#202831;color:#e8edf2;font:15px system-ui,sans-serif}
header{padding:18px 24px;background:#151c24}h1{margin:0 0 8px;font-size:24px}
p{margin:5px 0;line-height:1.5}main{padding:18px 24px}
.controls{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:0 0 18px}
select,button,input{font:inherit}select,button{background:#344353;color:white;border:1px solid #6d8195;padding:7px 10px;border-radius:4px}
.stage{display:flex;gap:12px;flex-wrap:wrap}.panel{position:relative;width:550px;height:540px;overflow:hidden;background:#202831;border:1px solid #657180}
.panel.light{background:#dedede}.panel h2{font-size:15px;margin:0;padding:8px 10px;background:#0006}
.sprite{position:absolute;max-width:none;top:0;left:0}.pixel{image-rendering:pixelated}
#status{margin:14px 0}.links a{color:#a6d7ff;margin-right:14px}
</style><header><h1>0x201D 吸血鬼长袍 · 原版／高清画格对照</h1>
<p>全部动作组与方向均可选；按各帧锚点对齐。左侧原版按 4× 最近邻显示，右侧为原生画格直接导出的 4× PNG。</p></header>
<main><div class="controls"><label>动作 <select id="sequence"></select></label>
<button id="play">暂停</button><label>帧间隔 <input id="speed" type="range" min="60" max="300" value="110"></label>
<label><input id="light" type="checkbox">浅底</label></div>
<div class="stage"><div class="panel"><h2>原版</h2><img id="original" class="sprite pixel"></div>
<div class="panel"><h2>高清画格 4×</h2><img id="painted" class="sprite"></div></div>
<p id="status"></p><p class="links"><a href="walk-side-original-vs-native-4x.gif">侧向步行 GIF</a>
<a href="walk-front-original-vs-native-4x.gif">正向步行 GIF</a>
<a href="split-robe-original-vs-native-4x.gif">分离衣摆 GIF</a>
<a href="combat-original-vs-native-4x.gif">战斗动作 GIF</a>
<a href="walk-side-hue-2944.gif">侧向 Hue 2944 GIF</a>
<a href="walk-front-hue-2944.gif">正向 Hue 2944 GIF</a></p></main>
<script>const sequences=__SEQUENCES__;
const select=document.getElementById('sequence'),a=document.getElementById('original'),b=document.getElementById('painted'),status=document.getElementById('status');
for(const [i,s] of sequences.entries()){const o=document.createElement('option');o.value=i;o.textContent=`组 ${String(s.group).padStart(2,'0')} · 方向 ${s.direction} · ${s.frames.length} 帧`;select.append(o)}
let current=sequences.findIndex(s=>s.group===0&&s.direction===2),index=0,playing=true,timer;
select.value=current;
function render(){const s=sequences[current],f=s.frames[index];a.src='../../equipment-0x201D-0x1718-0x13FF-v1/source/'+f.source;
a.style.width=(f.width*4)+'px';a.style.height=(f.height*4)+'px';a.style.left=(275-f.centerX*4)+'px';a.style.top=(370-(f.height+f.centerY)*4)+'px';
b.src='../0x201D/'+f.hd;b.style.width=f.hdSize[0]+'px';b.style.height=f.hdSize[1]+'px';b.style.left=(275-f.hdCenter[0])+'px';b.style.top=(370-f.hdSize[1]-f.hdCenter[1])+'px';
status.textContent=`组 ${String(s.group).padStart(2,'0')}，方向 ${s.direction}，第 ${String(f.frame).padStart(2,'0')} 帧 / ${s.frames.length}`}
function schedule(){clearInterval(timer);timer=setInterval(()=>{if(playing){index=(index+1)%sequences[current].frames.length;render()}},Number(document.getElementById('speed').value))}
select.onchange=()=>{current=Number(select.value);index=0;render()};document.getElementById('play').onclick=e=>{playing=!playing;e.target.textContent=playing?'暂停':'播放'};
document.getElementById('speed').oninput=schedule;document.getElementById('light').onchange=e=>{document.querySelectorAll('.panel').forEach(p=>p.classList.toggle('light',e.target.checked))};
render();schedule();</script></html>"""
    (REVIEW / "index.html").write_text(html.replace("__SEQUENCES__", data))
    print(f"Wrote {len(sequences)} sequences and six comparison GIFs to {REVIEW}")


if __name__ == "__main__":
    main()
