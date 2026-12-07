# 0x1270–0x16FE 普通物品 3D 模型

本批接续普通物品目录中的上一个 Graphic，选取 1,000 件。保留原图及裁框、游戏挂点、TileData 和地图使用记录。按[静态物体 3D 建模流程](../../../docs/uo-static-item-modeling-workflow.md)生成四视图、素模回投和成品对照。[逐件设计参数](design.json) · [原图与元数据](../../../art/item/1270-16fe-orthographic-v2/references.json)

- 熔岩铺块保留原图中的冷热区域和占格边界，以独立表面表现冷却岩壳与发光熔岩。德行与海盗标志区分铺面、框线和镶嵌区域。
- 旗帜按原图的挂法、宽度、下摆与配色建模，重绘各组棋格、菱形、分色和卷纹。盾牌、展示铠甲、器具及拼装件分别记录外形、朝向和材质。望远镜、木制大型道具和木桶以各 Graphic 的可见部件建模。
- 每件有高低两档几何。各档的崭新、陈旧 PBR 分别嵌入独立 GLB，高模贴图为 1024 px，低模为 256 px。Hue 验证覆盖可染表面、底色与发光贴图，保留法线和 ORM。原图只露出一侧时，背面、厚度和部分接合方式按物品数据推定。
- `0x1646` 的原图全透明，成品保持透明，素模显示定位标记。37 件带动画记录的物品按对应 Graphic 的静态姿态交付。

## 原图、旧版和新版对照

[打开 Three.js 逐件对照](http://127.0.0.1:4181/tools/item-catalog/orthographic-1270-16fe/)。选择 Graphic 可查看高模成品、素模回投和四视图。每件的 3D 对照共用相机、缩放、挂点和灯位，原图保留精灵自带的明暗。交互预览支持高低模、两套表面状态和 Hue。目录中本批的旧版栏均标为「无旧模型」。

- [熔岩过渡砖 0x131E](../../../art/item/1270-16fe-orthographic-v2/comparisons/131E.png)
- [旗帜 0x1586](../../../art/item/1270-16fe-orthographic-v2/comparisons/1586.png)
- [嵌纹地砖 0x149F](../../../art/item/1270-16fe-orthographic-v2/comparisons/149F.png)
- [透明 Graphic 0x1646](../../../art/item/1270-16fe-orthographic-v2/comparisons/1646.png)
- [模型清单和校验值](../../../art/item/1270-16fe-orthographic-v2/manifest.json) · [验收记录](../../../art/item/1270-16fe-orthographic-v2/verification.json)
