# 0x16FF–0x1B02 普通物品 3D 模型

本批从普通物品目录顺序取 1,000 件。每个 Graphic 都记录原图、裁框、绘制挂点、TileData 和地图使用数据，并保存素模回投、正侧顶底四视图与成品对照。模型按[静态物体建模流程](../../../docs/uo-static-item-modeling-workflow.md)组织。[建模参数](design.json) · [原图索引](../../../art/item/16ff-1b02-orthographic-v2/references.json)

- 水池和喷泉区分石质围边、缺口、盆腔和喷水阶段。灯塔、轨道、岩浆瀑布和传送拼片分别记录方向、部件和占格。器皿区分瓶身、瓶口、液体与支架。
- 每件含两档几何，每档各有崭新和陈旧的 PBR 导出。高模贴图为 1024 px，低模为 256 px。Hue 可调整可染表面的底色和发光色，保留法线和 ORM。
- 106 件带动画记录的 Graphic 按静态姿态交付，保留动画来源记录。全透明的 `0x1903` 成品仍透明，素模预览显示挂点标记。背面、厚度和遮挡处按地图、物品数据和同组部件推定。

## 同视角对照

[打开 Three.js 预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-16ff-1b02/)。选择 Graphic 可看原图、旧版栏和新版，并切换高低模、崭新或陈旧、Hue。每件 3D 对照共用挂点、相机、缩放和灯位。原图使用原始绘制明暗。本批旧版栏均标为「无旧模型」。

- [喷泉 0x1741](../../../art/item/16ff-1b02-orthographic-v2/comparisons/1741.png)
- [传送拼片 0x17D3](../../../art/item/16ff-1b02-orthographic-v2/comparisons/17D3.png)
- [岩浆瀑布 0x1A25](../../../art/item/16ff-1b02-orthographic-v2/comparisons/1A25.png)
- [灯塔拼片 0x1AD0](../../../art/item/16ff-1b02-orthographic-v2/comparisons/1AD0.png)
- [模型清单](../../../art/item/16ff-1b02-orthographic-v2/manifest.json) · [验收记录](../../../art/item/16ff-1b02-orthographic-v2/verification.json)
