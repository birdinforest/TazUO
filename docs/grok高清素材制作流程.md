# Grok 高清素材制作流程

本文件索引待完成名单、待审核页和登记快照。生成和重出候选时，严格按[高清静态精灵制作指导](grok-bot-hd-static-sprite-workflow.md)执行，缩小按其中的[缩小技术方案](grok-bot-hd-static-sprite-workflow.md#缩小技术方案)。验收仍按[静态精灵重绘指引](skara-hd-static-sprite-guide.md)。母本是连续手绘，质量以钱袋母本为准。轮廓填色、遮罩乘底色和重复条纹会得到构成形状的色块，不能代替手绘。用户要求重做时，丢掉该 Graphic 本轮已画出的母本、底色和修正提示，从第 1 步重读原版静态图。第 6 步每次审查按标准打分，不通过的母本保留。同一次要求最多画 5 张。都未达到通过线时，用最高分的母本继续缩小。

画板优先透明。绘图工具不支持透明时，使用纯白画板。画板不透明时，用 `tools/hd_static_fit.py` 去掉连到页边的页色，按色度和明暗做软遮罩，预乘后只做一次 Lanczos，再去掉贴着物体的半透明软边，并清掉连到外缘的近白，得到同编号的 `<Graphic>-albedo.png`。成品 alpha 只有 0 和 255。不把原版 alpha 最近邻铺回 4 倍画布。

多件静态物体可用 [ImageGen 拼板制作](grok-bot-hd-static-sprite-workflow.md#imagegen-拼板制作)。按原图宽高各乘 4 计算格位，一次生成共用母图，按原生坐标切格并逐件验收导入。

## 四张名单

| 名单 | 位置 | 作用 |
| --- | --- | --- |
| 待完成 | [高清素材待完成](高清素材待完成.md) | SkaraHD 清单里的静态精灵中，还没有写进登记表、也没有搁置的条目。数据副本是 [hd-static-pending.json](hd-static-pending.json)。 |
| 待审核 | [高清素材待审核](高清素材待审核.html) | 每条并排显示原版、当前游戏底色和候选底色，提供「通过」和「拒绝」。 |
| 暂时搁置 | [高清素材暂时搁置](高清素材暂时搁置.md) | 待完成名单跳过这些物体。重做的候选会进入待审核页，通过时才从搁置名单移除。数据副本是 [hd-static-shelved.json](hd-static-shelved.json)。 |
| 登记 | [高清素材登记](高清素材登记.md) | `tools/skara-hd.py` 中 `authored_statics` 的可读快照。构建器以那份字典为准，数据副本是 [hd-static-registry.json](hd-static-registry.json)。 |

地表四档、共用色板和过渡遮罩由生成器成批维护，不在 `authored_statics` 里，因此不进入待完成名单。

## 排序与本轮范围

待完成名单先排物体，再排建筑，再排地表与特效。同一组里按 Graphic 升序。序号 1–20 是本轮要做成候选的物体。它们在通过之前一直留在待完成名单里。

## 通过之后发生什么

审核页只接受本地服务提交：

```sh
python3 docs/hd-static-review-server.py
```

打开 <http://127.0.0.1:8765/>。页顶可以在「静态素材」和「装备动画」之间切换。装备动画可选 0x201D 吸血鬼长袍、0x1718 法师帽和 0x13FF 刀，播放全部 35 个动作和 5 个方向，帧间隔可选 100ms、200ms、300ms，也可以停在单帧上查看。点击「通过」后，服务会：

1. 把候选的底色、法线、粗糙度、AO 和面标记写入 `tools/skara-sources/statics/`，并替换 `src/ClassicUO.Client/Data/WorldMaterials/SkaraHD/` 里的同名运行时贴图。
2. 把该 Graphic 和它的材质写入 `authored_statics`。全地图静态候选在审核条目中设 `worldStatic: true`，通过时在各本地材质包的 `world-statics.json` 登记独立静态定义。候选目录的 `original.png` 可提供对应地图版本的原图。
3. 从待审核、待完成和搁置名单删除对应条目，重写登记快照，并在候选目录的 `meta.json` 写入 `quality: high`。

[「3D 模型」分页](http://127.0.0.1:8765/?tab=models)可拖动旋转、滚轮缩放红龙静态 GLB，并切换正面、侧面和背面机位。首次使用需在仓库根目录运行 `npm ci --prefix tools/dragon-3d`，通过同一个本地审核服务打开即可。

点击「拒绝」会将整个候选目录移入 `art/hd-static-review/refuse/`，把候选从审核页隐藏，保留原有游戏贴图和搁置条目。

替换前的五张运行时贴图会另存到 `src/ClassicUO.Client/Data/WorldMaterials/SkaraHD_backup_<Graphic>_<时间>/`。

候选文件放在 `art/hd-static-review/<Graphic>/`，文件名与运行时一致：`<Graphic>-albedo.png`、`<Graphic>-normal.png`、`<Graphic>-roughness.png`、`<Graphic>-ao.png`、`<Graphic>-faces.png`。
