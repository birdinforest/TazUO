# Grok 高清素材制作流程

本文件索引待完成名单、待审核页和登记快照。生成和重出候选时，严格按[高清静态精灵制作指导](grok-bot-hd-static-sprite-workflow.md)执行，缩小按其中的[缩小技术方案](grok-bot-hd-static-sprite-workflow.md#缩小技术方案)。验收仍按[静态精灵重绘指引](skara-hd-static-sprite-guide.md)。母本是连续手绘，质量以钱袋母本为准。轮廓填色、遮罩乘底色和重复条纹会得到构成形状的色块，不能代替手绘。重新工作丢掉该 Graphic 本轮已画出的母本、底色和修正提示，从第 1 步重读原版静态图。同一次要求最多重画 5 张，都未通过则停住，不交出未通过的母本。

画板优先透明。绘图工具不支持透明时，使用纯白画板。画板不透明时，用 `tools/hd_static_fit.py` 从 JPEG 取颜色，再把原版静态图的 alpha 写回去，得到同编号的 `<Graphic>-albedo.png`。

## 三张名单

| 名单 | 位置 | 作用 |
| --- | --- | --- |
| 待完成 | [高清素材待完成](高清素材待完成.md) | SkaraHD 清单里的静态精灵中，还没有写进登记表的全部条目。数据副本是 [hd-static-pending.json](hd-static-pending.json)。 |
| 待审核 | [高清素材待审核](高清素材待审核.html) | 已经生成候选底色的条目。每条显示候选底色和「通过」。 |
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
2. 把该 Graphic 和它的材质写入 `authored_statics`。
3. 从待审核列表和待完成列表删除它，并重写登记快照。

替换前的五张运行时贴图会另存到 `src/ClassicUO.Client/Data/WorldMaterials/SkaraHD_backup_<Graphic>_<时间>/`。

候选文件放在 `art/hd-static-review/<Graphic>/`，文件名与运行时一致：`<Graphic>-albedo.png`、`<Graphic>-normal.png`、`<Graphic>-roughness.png`、`<Graphic>-ao.png`、`<Graphic>-faces.png`。
