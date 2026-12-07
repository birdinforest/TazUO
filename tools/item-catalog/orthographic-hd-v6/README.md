# UO 高清图重建 V6

覆盖 V5 的 73 个 Graphic。原始 UO PNG、4× 高清成品与原生母稿均在本批目录按 `XXXX.png` 保留。高清图定部件与材质方向。贴图从母稿的对应表面采样，生成独立的 UV 底色、切线法线及 ORM。木牌面、展开卷轴和布面使用校正后的母稿区域。骨质、纸卷、皮革、石材和炭块选取材质区域。遮挡处和底面由同族结构推定。

[逐件预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-hd-v6/?graphic=1F23) · [模型清单](../../../art/item/1b09-1f4d-hd-orthographic-v6/manifest.json) · [验收记录](../../../art/item/1b09-1f4d-hd-orthographic-v6/verification.json)

从仓库根目录执行。渲染和导出使用本地 4181 HTTP 服务及 Chrome。可用 `TAZUO_PLAYWRIGHT` 指定 Playwright 的模块目录。PNG 处理需要 NumPy、OpenCV 和 Pillow。

```sh
batch=tools/item-catalog/orthographic-hd-v6
python3 "$batch/prepare.py"
TAZUO_REPLACE=1 node "$batch/render.cjs" raw
python3 "$batch/fit.py"
TAZUO_REPLACE=1 node "$batch/render.cjs" geometry
TAZUO_REPLACE=1 node "$batch/render.cjs" bare
node "$batch/assembly.cjs"
python3 "$batch/bake.py"
TAZUO_REPLACE=1 node "$batch/render.cjs" export
TAZUO_REPLACE=1 node "$batch/render.cjs" finished
node "$batch/browser-qa.cjs"
python3 "$batch/register.py"
python3 tools/item-catalog/build.py validate
```

`visual-review.json` 保存当次人工看图记录。`register.py` 逐件检查这份记录、两套几何、四种 GLB、编号原图和高清图并登记为 `verifying`。先保留已有候选，再追加 V6。Hue 通过 GLB 材质的 `extras.hueChannel` 标识和 Three.js 预览实现。可从本机 `hues.mul` 取色，并下载染色版本。炭火发光、阴影、字饰和印刷文字保留固定颜料。
