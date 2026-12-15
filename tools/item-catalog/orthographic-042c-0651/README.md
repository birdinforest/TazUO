# 0x042C–0x0651 普通物品 3D 模型

本批接续 `0x01E6–0x042B`，按普通物品目录选择 550 个 Graphic。按[静态物体建模流程](../../../docs/uo-static-item-modeling-workflow.md)保存原图裁框、游戏挂点、TileData、地图及多组件使用记录与现有候选。单张斜视精灵可见的结构用于拟定正视轮廓和其余三面。背面、厚度、连接方式及局部磨损采用同类构件和物品数据推定。[逐件设计参数](design.json) · [逐件原图与元数据](../../../art/item/042c-0651-orthographic-v2/references.json)

- 拱券区分转角、贴墙、柱脚和悬空段。炉体保留烟道、砖层、左右拼片及炉门，台阶区分直段、弧段和带石护边构件。
- 木地板根据图中板缝的走向和断点调整拼板；同类石地板区分铺法、镶边和破损轮廓。屋顶用坡面、脊线和瓦片层叠构成，帆布梁与茅草边缘独立建模。
- 每件提供高低模各两种材质状态。高模内嵌 1024 px、低模内嵌 256 px 底色、切线法线和 ORM。各材质使用自行生成的图集，逐件调整色调、接缝和几何细节。Hue 改变适用表面的底色。固定火焰、蜡芯及内腔保持各自配色。带动画元数据的 Graphic 在此批采用对应静态姿态。

## 原图、旧版和新版对照

[打开 Three.js 逐件预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-042c-0651/)后，选择 Graphic 可查看原图、旧版和新版，以及素模回投和四视图。逐件共用投影、缩放、挂点和灯位。新版成品对照展示高模的崭新与陈旧状态，交互预览可切到低模。原图保留精灵原有明暗。

旧版沿用已登记候选，适用于 `0x04AB`、`0x05CE`、`0x05CF`、`0x05D0`。其余 546 件在旧版栏显示「无旧模型」。

- [木地板 0x04AB](../../../art/item/042c-0651-orthographic-v2/comparisons/04AB.png)
- [木瓦 0x05CE](../../../art/item/042c-0651-orthographic-v2/comparisons/05CE.png)
- [拱券 0x0438](../../../art/item/042c-0651-orthographic-v2/comparisons/0438.png)
- [拱券素模回投](../../../art/item/042c-0651-orthographic-v2/bare/0438.png)
- [逐件模型路径和校验值](../../../art/item/042c-0651-orthographic-v2/manifest.json) · [验收记录](../../../art/item/042c-0651-orthographic-v2/verification.json)
