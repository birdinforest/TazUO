# 0x0E54–0x126F 普通物品 3D 模型

本批从普通物品目录接续选取 1,000 个 Graphic。逐件保留原图、透明裁框、游戏挂点、TileData、地图与多组件使用记录。按照[静态物体建模流程](../../../docs/uo-static-item-modeling-workflow.md)生成四视图、素模回投及成品对照。[逐件设计参数](design.json) · [原图与元数据](../../../art/item/0e54-126f-orthographic-v2/references.json)

- 织机保留机架、经线、卷轴和织物层，纺车区分轮缘、辐条、轮座和踏板。乐器、器皿、宝石和容器按可辨认的轮廓与材质分件。
- 墓碑区分平顶、圆顶、碑柱、双碑与底座。石刻、壁毯和画作的饰纹重新绘制。机关与法术效果按对应 Graphic 的静态外观交付。背面、厚度与部分连接方式根据可见结构和物品数据推定。
- 每件提供两套几何与两套 PBR 表面状态，导出为四个独立 GLB。高模内嵌 1024 px、低模内嵌 256 px 的底色、切线法线与 ORM。Hue 染色保留数据贴图。
- `0x1014`、`0x1018`、`0x1158` 和 `0x115E` 是全透明原图。成品保持透明，素模视图提供定位标记。目录里有 57 件带动画记录，本批交付对应的静态姿态。

## 原图、旧版和新版对照

[打开 Three.js 逐件对照](http://127.0.0.1:4181/tools/item-catalog/orthographic-0e54-126f/)。选择 Graphic 可查看成品、素模回投和四视图，并切换模型档位、表面状态和 Hue。每件对照共用相机、比例、挂点和灯位，原图保留原有明暗。本批的旧版栏均标为「无旧模型」。

- [织机 0x105F](../../../art/item/0e54-126f-orthographic-v2/comparisons/105F.png)
- [墓碑 0x1165](../../../art/item/0e54-126f-orthographic-v2/comparisons/1165.png)
- [石刻 0x121D](../../../art/item/0e54-126f-orthographic-v2/comparisons/121D.png)
- [透明 Graphic 0x1018](../../../art/item/0e54-126f-orthographic-v2/comparisons/1018.png)
- [模型清单与校验值](../../../art/item/0e54-126f-orthographic-v2/manifest.json) · [验收记录](../../../art/item/0e54-126f-orthographic-v2/verification.json)
