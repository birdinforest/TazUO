"""Publish a mobile-friendly HTML & GIF preview of the repaired rigid 3D waterwheels to PC15."""

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import uo_pc15 as pc

BLENDER_DIR = ROOT / "art/item/animated-statics-fix/wheels/blender"
OUT_DIR = ROOT / "art/item/animated-statics-fix/wheels/mobile-preview"
PID = "uo-hd-waterwheel-rigid-3d-v1"
TITLE = "刚体 3D 水车修复预览（3DD8 & 3D6C）"


def build_assets():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    generated = {}
    for fam, ids in [
        ("3DD8", ["3DD8", "3DD9", "3DDA", "3DDB"]),
        ("3D6C", ["3D6C", "3D6D", "3D6E", "3D6F"]),
    ]:
        # 1. Close-up repaired rotating wheel GIF on dark backdrop for iPhone clarity
        frames = []
        for cid in ids:
            im = Image.open(BLENDER_DIR / f"{cid}-albedo.png").convert("RGBA")
            bg = Image.new("RGBA", (im.width, im.height), (22, 26, 32, 255))
            bg.alpha_composite(im)
            w = 560
            h = round(w * im.height / im.width)
            frames.append(bg.convert("RGB").resize((w, h), Image.Resampling.LANCZOS))
        solo_path = OUT_DIR / f"{fam}-fixed.gif"
        frames[0].save(
            solo_path,
            save_all=True,
            append_images=frames[1:],
            duration=220,
            loop=0,
            optimize=True,
        )

        # 2. Compact mobile-width Before/After animated comparison GIF
        cmp_in = Image.open(BLENDER_DIR / f"{fam}-compare.gif")
        dur = cmp_in.info.get("duration", 240)
        cmp_frames = []
        for fi in range(cmp_in.n_frames):
            cmp_in.seek(fi)
            fr = cmp_in.convert("RGB")
            cw = 840
            ch = round(cw * fr.height / fr.width)
            cmp_frames.append(fr.resize((cw, ch), Image.Resampling.LANCZOS))
        cmp_path = OUT_DIR / f"{fam}-compare-mobile.gif"
        cmp_frames[0].save(
            cmp_path,
            save_all=True,
            append_images=cmp_frames[1:],
            duration=dur,
            loop=0,
            optimize=True,
        )

        # 3. Mobile-sized 4-frame comparison sheet (tap to open full-res)
        strip = Image.open(BLENDER_DIR / f"{fam}-final-compare.png").convert("RGB")
        sw = 1200
        sh = round(sw * strip.height / strip.width)
        strip_mobile = OUT_DIR / f"{fam}-strip-mobile.png"
        strip.resize((sw, sh), Image.Resampling.LANCZOS).save(
            strip_mobile, optimize=True
        )

        generated[fam] = {
            "solo": solo_path,
            "cmp_mobile": cmp_path,
            "cmp_full": BLENDER_DIR / f"{fam}-compare.gif",
            "strip_mobile": strip_mobile,
            "strip_full": BLENDER_DIR / f"{fam}-final-compare.png",
        }
    return generated


def build_html():
    return """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>刚体 3D 水车动画修复 · 手机预览</title>
<style>
  :root {
    --bg: #0f1318;
    --card: #181e27;
    --border: #2a3444;
    --text: #e8edf4;
    --muted: #98a6b8;
    --accent: #e5b869;
    --ok: #5cd69a;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 16px 14px 40px;
    background: var(--bg);
    color: var(--text);
    font: 15px/1.55 -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", sans-serif;
    -webkit-text-size-adjust: 100%;
  }
  .wrap { max-width: 720px; margin: 0 auto; }
  header {
    padding: 4px 2px 14px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 16px;
  }
  h1 {
    font-size: 20px;
    line-height: 1.3;
    margin: 0 0 6px;
    color: var(--accent);
  }
  .sub { margin: 0; color: var(--muted); font-size: 13px; }
  .pills {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 12px 0 0;
  }
  .pill {
    display: inline-block;
    padding: 6px 12px;
    border-radius: 999px;
    background: var(--card);
    border: 1px solid var(--border);
    color: var(--text);
    text-decoration: none;
    font-size: 13px;
    font-weight: 500;
  }
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 14px;
    margin-bottom: 18px;
  }
  .card h2 {
    margin: 0 0 4px;
    font-size: 17px;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .badge {
    font-size: 11px;
    font-weight: 600;
    color: #0b2619;
    background: var(--ok);
    padding: 2px 8px;
    border-radius: 999px;
    white-space: nowrap;
  }
  .meta { color: var(--muted); font-size: 13px; margin: 0 0 12px; }
  .label {
    font-size: 12px;
    font-weight: 600;
    color: var(--accent);
    margin: 12px 0 6px;
    letter-spacing: 0.02em;
  }
  .media-box {
    display: block;
    background: #0a0d11;
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    text-decoration: none;
  }
  .media-box img {
    display: block;
    width: 100%;
    height: auto;
  }
  .caption {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 7px 10px;
    font-size: 12px;
    color: var(--muted);
    background: #121720;
  }
  .caption span.cta { color: var(--accent); }
  details {
    margin-top: 12px;
    border-top: 1px solid var(--border);
    padding-top: 10px;
  }
  summary {
    cursor: pointer;
    color: var(--accent);
    font-size: 13px;
    font-weight: 500;
  }
  .specs {
    width: 100%;
    border-collapse: collapse;
    margin-top: 8px;
    font-size: 13px;
  }
  .specs td {
    padding: 6px 4px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }
  .specs td:first-child { color: var(--muted); width: 34%; }
  code {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12px;
    color: #cde3ff;
    word-break: break-all;
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>刚体 3D 水车动画修复 · 手机预览</h1>
    <p class="sub">Blender Cycles 刚体 8 辐橡木与锻铁水车 · 每帧严格旋转 11.25° · 零形变 / 零辐条闪烁</p>
    <div class="pills">
      <a class="pill" href="#wheel-3dd8">3DD8–3DDB（矿洞水车）</a>
      <a class="pill" href="#wheel-3d6c">3D6C–3D6F（对称朝向）</a>
      <a class="pill" href="#model-3d">已入库 3D 模型</a>
    </div>
  </header>

  <section class="card" id="wheel-3dd8">
    <h2><span>0x3DD8 – 0x3DDB 矿洞水车</span><span class="badge">已导入运行包</span></h2>
    <p class="meta">对应你截图里矿洞双水车朝向。左图原版高清帧轮缘蠕动、辐条消失；右图为刚体 3D 渲染新帧。</p>

    <div class="label">修复前 vs 修复后（动态 GIF 对比 · 点图看原尺寸）</div>
    <a class="media-box" href="3DD8-compare.gif">
      <img src="3DD8-compare-mobile.gif" alt="3DD8 修复前后动态对比 GIF">
      <div class="caption"><span>左：旧高清形变帧 ｜ 右：新刚体 3D 帧</span><span class="cta">原图 GIF ›</span></div>
    </a>

    <div class="label">修复后单独放大预览（4 帧循环）</div>
    <a class="media-box" href="3DD8-fixed.gif">
      <img src="3DD8-fixed.gif" alt="3DD8 修复后单独放大 GIF">
      <div class="caption"><span>712×648 4× 刚体渲染 · 5 通道已同步</span><span class="cta">放大 ›</span></div>
    </a>

    <details>
      <summary>展开 4 帧逐格静态对照图（可双指缩放细看）</summary>
      <div style="margin-top:8px">
        <a class="media-box" href="3DD8-final-compare.png">
          <img src="3DD8-strip-mobile.png" alt="3DD8 四帧静态对照">
          <div class="caption"><span>原生 / 旧高清 / 新刚体 3D 逐帧对照</span><span class="cta">原尺寸 PNG ›</span></div>
        </a>
      </div>
    </details>
  </section>

  <section class="card" id="wheel-3d6c">
    <h2><span>0x3D6C – 0x3D6F 对称朝向水车</span><span class="badge">已导入运行包</span></h2>
    <p class="meta">同系列另一朝向（Map 5 共 9 处实景实例），同样替换为刚体 3D 旋转帧并同步五通道。</p>

    <div class="label">修复前 vs 修复后（动态 GIF 对比 · 点图看原尺寸）</div>
    <a class="media-box" href="3D6C-compare.gif">
      <img src="3D6C-compare-mobile.gif" alt="3D6C 修复前后动态对比 GIF">
      <div class="caption"><span>左：旧高清形变帧 ｜ 右：新刚体 3D 帧</span><span class="cta">原图 GIF ›</span></div>
    </a>

    <div class="label">修复后单独放大预览（4 帧循环）</div>
    <a class="media-box" href="3D6C-fixed.gif">
      <img src="3D6C-fixed.gif" alt="3D6C 修复后单独放大 GIF">
      <div class="caption"><span>712×648 4× 刚体渲染 · 5 通道已同步</span><span class="cta">放大 ›</span></div>
    </a>

    <details>
      <summary>展开 4 帧逐格静态对照图（可双指缩放细看）</summary>
      <div style="margin-top:8px">
        <a class="media-box" href="3D6C-final-compare.png">
          <img src="3D6C-strip-mobile.png" alt="3D6C 四帧静态对照">
          <div class="caption"><span>原生 / 旧高清 / 新刚体 3D 逐帧对照</span><span class="cta">原尺寸 PNG ›</span></div>
        </a>
      </div>
    </details>
  </section>

  <section class="card" id="model-3d">
    <h2><span>3D 模型归档信息</span><span class="badge">GLB 已登记</span></h2>
    <p class="meta">未畸变米制刚体 3D 水车（带 5 套内嵌 PBR 贴图与 360° <code>WaterwheelSpin</code> 动画片段）已放入 TazUO 模型目录。</p>
    <table class="specs">
      <tr><td>模型目录</td><td><code>art/item/models/item/3D6C/</code><br><code>art/item/models/item/3DD8/</code></td></tr>
      <tr><td>Blender 工程</td><td><code>art/item/waterwheel-3d-v1/*.blend</code></td></tr>
      <tr><td>尺寸 (glTF Y-up)</td><td>高 3.485 m × 宽 1.856 m（1 格轴跨 1.16 m）</td></tr>
      <tr><td>几何与材质</td><td>58 部件 / 10,048 顶点 / 5 PBR 材质 / 15 内嵌贴图</td></tr>
      <tr><td>动画片段</td><td><code>WaterwheelSpin</code>（360° 线性刚体旋转）</td></tr>
    </table>
  </section>
</div>
</body>
</html>
""".encode()


def main():
    assets = build_assets()
    page = build_html()

    files = {
        ".reports/waterwheel.html": page,
        ".reports/index.html": page,
    }
    for fam, paths in assets.items():
        files[f".reports/{fam}-fixed.gif"] = paths["solo"]
        files[f".reports/{fam}-compare-mobile.gif"] = paths["cmp_mobile"]
        files[f".reports/{fam}-compare.gif"] = paths["cmp_full"]
        files[f".reports/{fam}-strip-mobile.png"] = paths["strip_mobile"]
        files[f".reports/{fam}-final-compare.png"] = paths["strip_full"]

    bundle = {
        "items": {},
        "pages": 1,
        "source": "waterwheel-rigid-3d-v1",
        "workflow": "刚体 3D 水车动画修复与模型归档（只读手机预览）",
        "generation": {},
    }
    files[".uo.json"] = json.dumps(bundle, ensure_ascii=False, sort_keys=True).encode(
        "utf-8"
    )

    # Upload (idempotent: if PID exists with same empty items, allow updating .reports cleanly)
    res = pc.upload(files, PID, TITLE)
    print("Uploaded to PC15:", res)
    base_url = f"{pc.HOME}/api/projects/{PID}/reports"
    print("Mobile page:", f"{base_url}/waterwheel.html")
    print("3DD8 compare GIF:", f"{base_url}/3DD8-compare-mobile.gif")
    print("3D6C compare GIF:", f"{base_url}/3D6C-compare-mobile.gif")


if __name__ == "__main__":
    main()
