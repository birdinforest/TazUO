# 0x0652–0x0A5F 普通物品 3D 模型

本批从普通物品目录按 Graphic 接续选取 1,000 件。原图裁框、绘制挂点、TileData、地图与多组件使用资料及旧候选按 Graphic 保存。按[静态物体 3D 建模流程](../../../docs/uo-static-item-modeling-workflow.md)生成四视图和素模回投。未露出的背面、厚度与部分连接面按原图及物品数据推定。[逐件设计参数](design.json) · [原图与元数据](../../../art/item/0652-0a5f-orthographic-v2/references.json)

- 门扇区分铁板、空心栅栏、藤编、直拼木板和木斜撑。成对 Graphic 依据原图转向，并保留游戏高度、门轴侧和开合姿态。台阶分直段、转角、弧段、内凹和天然岩阶。桥索、栏杆、烟道和炉口分别建模。
- 家具保留抽屉、柜门、边框与床架。器皿根据用途区分内腔、口沿、提手和盖子。火焰、蜂群和水花保留为供比较的静态姿态。
- 每件四个 GLB。高模内嵌 1024 px、低模内嵌 256 px 底色、法线和 ORM。崭新和陈旧状态都可 Hue 染色，保留材质的数据贴图及有固定色的火焰和瞳芯等细节。

## 原图、旧版和新版对照

[打开 Three.js 预览](http://127.0.0.1:4181/tools/item-catalog/orthographic-0652-0a5f/)后选择 Graphic，查看成品对照、素模回投和四视图。每件物品的两版 3D 使用同一相机、缩放、挂点和灯位。成品对照里的新版分为崭新、陈旧两行，高低模可在交互区切换。原图沿用精灵原有的明暗。

本批 8 件有旧候选，分别是 `0x06A5`、`0x06AD`、`0x0750`、`0x0752`、`0x0756`、`0x0757`、`0x0881`、`0x0887`。其余 992 件的旧版栏显示「无旧模型」。

- [木门 0x06A5](../../../art/item/0652-0a5f-orthographic-v2/comparisons/06A5.png)
- [石阶 0x0752](../../../art/item/0652-0a5f-orthographic-v2/comparisons/0752.png)
- [楼栏 0x0887](../../../art/item/0652-0a5f-orthographic-v2/comparisons/0887.png)
- [衣柜 0x0A51](../../../art/item/0652-0a5f-orthographic-v2/comparisons/0A51.png)
- [模型清单与校验值](../../../art/item/0652-0a5f-orthographic-v2/manifest.json) · [验收记录](../../../art/item/0652-0a5f-orthographic-v2/verification.json)
