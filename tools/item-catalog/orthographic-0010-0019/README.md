# 0x0010–0x0019 无横档木墙

按[静态物体 3D 建模标准流程](../../../docs/uo-static-item-modeling-workflow.md)逐件读取原版透明精灵及 TileData。原图所见为直接相接的竖木板、切口和狭窄立柱。新版移除旧候选中的横档、成排铁钉和加宽柱帽，正交轮廓采用独立竖板、真实接缝和浅色切口。UV、木板色差及风化按 Graphic 单独设定。Three.js 原点为地图格锚点，1.16 m 格宽，墙沿 X 或 Z 格边，独立柱和两面相接的柱位于格角。

- **0010–0013** 是中高直角墙、两个方向的平墙和独立柱。TileData 为 10 Z，模型可见高 1.360–1.415 m。
- **0014–0017** 是对应的矮墙和矮柱。TileData 为 5 Z，模型可见高 0.722–0.776 m。
- **0018–0019** 是两种朝向的最低平墙。TileData 为 3 Z，原图可见板身接近上一组，模型可见高采用 0.655 m。

可见高度、墙板深度及柱截面由像素跨度、地图挂点和按格投影拟合推定。TileData 与游戏碰撞高度保留在单件元数据中。背板从顶面退让，板正面有暗缝；高低模共享各段长度、占格端点与支承面。[逐件设计参数](design.json) · [原图](../../../art/item/0010-0019-orthographic-v2/source-sheet.png) · [四视图](../../../art/item/0010-0019-orthographic-v2/four-views.png)

## 原图、旧版和新版对照

每张图包含陈旧和崭新两行。旧版使用原先登记的 `next-100-v1` GLB，新版使用重新导出的高模 GLB。两版共用参考斜视、挂点、放大比例和灯位，原图保留游戏原有的裁框和明暗。每件的素模回投和尺寸验收可在验收报告中索引。

- 中高墙和柱。[0x0010](../../../art/item/0010-0019-orthographic-v2/comparisons/0010.png) · [0x0011](../../../art/item/0010-0019-orthographic-v2/comparisons/0011.png) · [0x0012](../../../art/item/0010-0019-orthographic-v2/comparisons/0012.png) · [0x0013](../../../art/item/0010-0019-orthographic-v2/comparisons/0013.png)
- 矮墙和柱。[0x0014](../../../art/item/0010-0019-orthographic-v2/comparisons/0014.png) · [0x0015](../../../art/item/0010-0019-orthographic-v2/comparisons/0015.png) · [0x0016](../../../art/item/0010-0019-orthographic-v2/comparisons/0016.png) · [0x0017](../../../art/item/0010-0019-orthographic-v2/comparisons/0017.png)
- 最低平墙。[0x0018](../../../art/item/0010-0019-orthographic-v2/comparisons/0018.png) · [0x0019](../../../art/item/0010-0019-orthographic-v2/comparisons/0019.png)

## 预览与导出

从仓库根目录提供本地 HTTP 服务，打开 `/tools/item-catalog/orthographic-0010-0019/`，选择 Graphic、高低模、崭新／陈旧／素模并下载 GLB。支持颜色选择或读取本机 `hues.mul`。各可见木质表面分别内嵌底色、切线法线、AO、粗糙度和金属度，贴图高模 1024 px，低模 256 px。Hue 只影响木面底色，板缝的暗色背板与其他 PBR 通道保持稳定。

运行 `python3 tools/item-catalog/orthographic-0010-0019/bake.py` 可重烘焙 PBR 贴图。`review.mjs` 提供 `checkGeometry`、`fourViews` 与 `compare`。四种组合按 Graphic 登记为 `verifying`，旧候选继续保留。[产品清单](../../../art/item/0010-0019-orthographic-v2/manifest.json) · [验收报告](../../../art/item/0010-0019-orthographic-v2/verification.json)
