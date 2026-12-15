# 0x0A60–0x0E53 普通物品 3D 模型

本批从普通物品目录接续选取 1,000 件。原图、裁框、绘制挂点、TileData、地图和多组件使用记录按 Graphic 保存。按[静态物体建模流程](../../../docs/uo-static-item-modeling-workflow.md)生成四视图、素模回投和成品对照。[逐件设计参数](design.json) · [原图与元数据](../../../art/item/0a60-0e53-orthographic-v2/references.json)

- 家具按床架、被褥、书架、柜体、桌椅及展柜分件。地毯区分整片、边角和流苏，局部件保留原来的占格形状。招牌根据店铺或公会主题重绘饰纹，板件与支架分别制作。
- 植物区分树干、枝条、树冠、树冠切片、叶簇和花瓣。树冠切片按原图的宽高与各高度的覆盖范围推定深度。小道具分别制作容器内腔、渔网网孔、卷轴卷边、箱盖与金属包边。
- 高模内嵌 1024 px、低模内嵌 256 px 底色、切线法线和 ORM。崭新与陈旧各导出一套，两档都验证了 Hue 染色及数据贴图保持一致。12 件带动画记录的物品以对应静态姿态交付。

## 原图、旧版和新版对照

[打开 Three.js 逐件预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-0a60-0e53/)。选择 Graphic 后可查看成品对照、素模回投和四视图。每件的旧版和新版 3D 共用相机、投影、缩放和灯位，原图保留已有明暗。交互预览可切换高低模、表面状态和 Hue。

`0x0BAD` 使用已登记的 Skara 旧模型。其余 999 件在旧版栏标为「无旧模型」。

- [公会与店铺标志中的旧模型对照 0x0BAD](../../../art/item/0a60-0e53-orthographic-v2/comparisons/0BAD.png)
- [地毯 0x0AC6](../../../art/item/0a60-0e53-orthographic-v2/comparisons/0AC6.png)
- [树冠 0x0CD4](../../../art/item/0a60-0e53-orthographic-v2/comparisons/0CD4.png)
- [水晶球 0x0E2D](../../../art/item/0a60-0e53-orthographic-v2/comparisons/0E2D.png)
- [模型清单和校验值](../../../art/item/0a60-0e53-orthographic-v2/manifest.json) · [验收记录](../../../art/item/0a60-0e53-orthographic-v2/verification.json)
