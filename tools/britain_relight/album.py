"""Create a self-contained offline QA page, with optional local notes."""

import base64
import json

from review import OUT, cams, ensure_art_dir, entries, load, qa


def png(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def album():
    record = load(OUT / "record.json")
    rows = {r["id"]: r for r in record["items"]}
    scenes = {
        "plaza": "不列颠广场",
        "house": "水池侧墙",
        "yard": "铁匠铺",
        "dock": "木码头",
    }
    data = {}
    for code, (title, scene, _, note) in entries.items():
        group = OUT / rows[code]["group"]
        data[code] = {
            "title": title,
            "note": note,
            "location": f"{scenes[scene]} · 机位 {cams[scene][0]}, {cams[scene][1]}",
            "frames": {
                k + "-" + t: png(qa / f"{code}-{k}-{t}.png")
                for k in ("before", "after", "mark", "previous")
                for t in ("day", "night")
            },
            "images": {
                label: png(path)
                for label, path in [
                    ("原画区域", group / "region.png"),
                    ("估算去光", group / "reflectance.png"),
                    ("原生画布", OUT / f"{code}.png"),
                    ("整组复拼", group / "reassembled.png"),
                ]
                + [
                    (label, OUT / "candidate" / f"{code}-{suffix}.png")
                    for label, suffix in [
                        ("底色", "albedo"),
                        ("法线", "normal"),
                        ("粗糙度", "roughness"),
                        ("环境遮蔽", "ao"),
                        ("分面", "faces"),
                    ]
                ]
            },
        }
    template = """<!doctype html><html lang="zh"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>不列颠 · 原画去光重建</title>
<style>
*{box-sizing:border-box}body{background:#10171b;color:#f0ede4;max-width:920px;margin:0 auto;font:16px/1.6 system-ui;padding:1rem}h1{font-size:clamp(23px,4vw,36px);margin:.2em 0}small,p{color:#bbcbce}strong,h2{color:#ffd784}h2{margin:0;font-size:21px}section{border:1px solid #37454a;padding:1rem;margin:1rem 0;border-radius:15px;background:#182328}nav{position:sticky;top:0;z-index:5;background:#10171bf7;padding:9px 0;display:flex;gap:8px;flex-wrap:wrap}
button,select,textarea{background:#23363d;color:#f0ede4;border:1px solid #516269;border-radius:9px;padding:8px 12px;font:inherit}button,select,summary{cursor:pointer}button[aria-pressed=true]{background:#ffdb91;color:#141e21}textarea{width:100%;margin-top:8px}figure{margin:0}figcaption{font-size:14px;margin:5px 0;color:#cedde0}img{display:block;width:100%;object-fit:contain;cursor:zoom-in}article{display:grid;grid-template-columns:1fr 1fr;gap:12px}article img{height:clamp(180px,34vw,340px);background:#0f1619}.maps{display:grid;gap:10px;grid-template-columns:repeat(3,1fr)}.maps img{height:125px;background:#263237}summary{margin:12px 0}dialog{background:#111b1f;border:none;width:min(95vw,1100px);color:white}dialog img{max-height:82vh;cursor:zoom-out}dialog::backdrop{background:#000d}a{color:#efc67a}footer{margin:1.4em 0;padding-bottom:2em}
@media(max-width:540px){article{grid-template-columns:1fr}nav button{font-size:15px;padding:7px 10px}.maps img{height:80px}section{padding:10px}}
</style>
<small>BRITAIN　/　去白边重生成　·　4× 五通道</small>
<h1>原画去光重建</h1><strong>8 个 Graphic　·　4 个机位　·　待人工 QA</strong>
<p>使用定稿原画 03 的局部估算固有色，用原生 MUL 锁定投影。PC26 生成新母图，脚本推导光照图。去光无法保证消除所有阴影。对照来自离线 TazUO 客户端，周围保留原生素材。金线取自单独的白天标色帧，夜间沿用相同范围。默认比较上批和本批，标线已关闭。点图可放大。</p>
<nav><button id="day" aria-pressed="true">正午</button><button id="night" aria-pressed="false">午夜</button><button id="outline" aria-pressed="false">显示标线</button><button id="source">对照原生</button></nav>
<main></main><footer><button id="save">下载 QA 记录</button> <span id="count"></span><p>评语保留在本页，关页前请下载。选择通过只记录评审意见，不写入正式素材库。</p></footer><dialog><button id="close">关闭</button><img alt="放大预览"></dialog>
<script>
const data=__DATA__, order=__ORDER__, version="__SHA__";
const $=s=>document.querySelector(s);
let period='day',marked=false,previous=true;
for(const id of order){
 const d=data[id],sec=document.createElement('section');sec.id='id'+id;
 sec.innerHTML='<h2>0x'+id+'　'+d.title+'</h2><small>'+d.location+'</small><article><figure><figcaption>原生实机</figcaption><img class="a" alt="对照"></figure><figure><figcaption>本批实机</figcaption><img class="b" alt="候选"></figure></article><p>'+d.note+'</p><details><summary>原画、复拼和五通道</summary><div class="maps"></div></details><select aria-label="评审结果"><option>待审</option><option>通过</option><option>返工</option></select><textarea rows=2 placeholder="记录这个 ID 的修改意见"></textarea>';
 for(const [label,url] of Object.entries(d.images)){const f=document.createElement('figure');f.innerHTML='<figcaption>'+label+'</figcaption><img loading=lazy alt="'+label+'">';f.querySelector('img').src=url;sec.querySelector('.maps').append(f)}
 $('main').append(sec)
}
function show(){
 for(const id of order){let f=data[id].frames; $('#id'+id+' figcaption').textContent=previous?'上批实机':'原生实机';$('#id'+id+' .a').src=f[(previous?'previous':'before')+'-'+period];$('#id'+id+' .b').src=f[(marked?'mark':'after')+'-'+period]}
 for(const p of ['day','night'])$('#'+p).setAttribute('aria-pressed',String(period===p));
 $('#outline').setAttribute('aria-pressed',String(marked));$('#outline').textContent=marked?'隐藏标线':'显示标线';
}
$('#source').onclick=()=>{previous=!previous;$('#source').textContent=previous?'对照原生':'对照上批';show()};
$('#day').onclick=()=>{period='day';show()};$('#night').onclick=()=>{period='night';show()};$('#outline').onclick=()=>{marked=!marked;show()};
document.addEventListener('click',e=>{if(e.target.tagName!=='IMG')return;const m=$('dialog');if(m.open)m.close();else{$('dialog img').src=e.target.src;m.showModal()}});
$('#close').onclick=()=>$('dialog').close();
function results(){return order.map(id=>({id,status:$('#id'+id+' select').value,note:$('#id'+id+' textarea').value}))}
function tally(){$('#count').textContent='已评 '+results().filter(x=>x.status!=='待审').length+' / '+order.length}
document.onchange=tally;
$('#save').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({assetsSHA:version,items:results()},null,2)],{type:'application/json'}));a.download='britain-clean-QA.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)};
show();tally();
</script></html>"""
    (ensure_art_dir(OUT) / "QA.html").write_text(
        template.replace("__DATA__", json.dumps(data, ensure_ascii=False))
        .replace("__ORDER__", json.dumps(list(entries)))
        .replace("__SHA__", record["assetsSHA"])
    )


if __name__ == "__main__":
    album()
