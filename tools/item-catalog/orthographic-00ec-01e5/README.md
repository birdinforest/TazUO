# 0x00EC–0x01E5 建筑构件

本批按[静态物体 3D 建模标准流程](../../../docs/uo-static-item-modeling-workflow.md)逐件读取 250 张原图和 TileData。所有构件沿用地图格挂点、相应方向和 1.16 m 格宽。游戏碰撞高度与投影拟合的可见高度分别记录。背面、墙厚、拱背、藤编截面和皮革张力依据可见轮廓与相邻构件推定。

## 结构与材质

- **00EC–00F7** 为青灰石墙和关闭状态的暗门。保留暗门变体各自的画布及挂点偏移。
- **00F8–0126** 为大理石墙、开洞拱窗、拱件和柱。原图的平墙、双线脚和多层线脚用不同剖面表达。
- **0127–0157** 为灰泥与木框墙、拱件、木梁、原木柱及玻璃窗。区分斜撑、顶端花格、竖框和蓝玻璃窗。高窗保留四列窗格。
- **0158–019A** 为砂岩墙、带饰带的拱件、悬挑砌块、坡形垛口、柱和压顶。饰带保留独立区域和粗糙度。
- **019B–01CE** 为撑杆、藤编墙、掀板窗、皮革墙、码头桩及少数砂岩混合件。按原图保留横撑、绑带与露出的洞口。开着和收起的藤编板有独立几何。
- **01CF–01E5** 为棕灰乱石墙、窗、拱和中间短石楔。拱脚与悬空拱头的放置高度分别处理。

每个 Graphic 几何、显色和纹样参数独立，同族材质共用烘焙图集。高低模分别嵌入 1024/256 px 底色、法线和 ORM，各有崭新与陈旧版。Hue 调整可染石、木、灰泥、藤编和皮革表面的底色。玻璃、绳结与凹缝保留独立表现。[逐件设计](design.json) · [原图、碰撞数据和旧模型来源](../../../art/item/00ec-01e5-orthographic-v2/references.json)

## 逐件对照

十五件有旧版 Skara 模型，按相同相机、挂点、缩放与灯位重新渲染。旧模型各为一个既有表面版本，在崭新和陈旧两行复用同一旧版候选。其余 235 件本地目录无旧模型，对照中标注「无旧模型」。原图保留游戏精灵原来的明暗与透明裁框。

### 0x00EC–0x00F5

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-1.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-1.png)

[0x00EC](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00EC.png) · [0x00ED](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00ED.png) · [0x00EE](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00EE.png) · [0x00EF](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00EF.png) · [0x00F0](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F0.png) · [0x00F1](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F1.png) · [0x00F2](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F2.png) · [0x00F3](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F3.png) · [0x00F4](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F4.png) · [0x00F5](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F5.png)

### 0x00F6–0x00FF

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-1.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-2.png)

[0x00F6](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F6.png) · [0x00F7](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F7.png) · [0x00F8](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F8.png) · [0x00F9](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00F9.png) · [0x00FA](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00FA.png) · [0x00FB](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00FB.png) · [0x00FC](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00FC.png) · [0x00FD](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00FD.png) · [0x00FE](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00FE.png) · [0x00FF](../../../art/item/00ec-01e5-orthographic-v2/comparisons/00FF.png)

### 0x0100–0x0109

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-2.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-3.png)

[0x0100](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0100.png) · [0x0101](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0101.png) · [0x0102](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0102.png) · [0x0103](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0103.png) · [0x0104](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0104.png) · [0x0105](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0105.png) · [0x0106](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0106.png) · [0x0107](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0107.png) · [0x0108](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0108.png) · [0x0109](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0109.png)

### 0x010A–0x0113

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-2.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-4.png)

[0x010A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/010A.png) · [0x010B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/010B.png) · [0x010C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/010C.png) · [0x010D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/010D.png) · [0x010E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/010E.png) · [0x010F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/010F.png) · [0x0110](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0110.png) · [0x0111](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0111.png) · [0x0112](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0112.png) · [0x0113](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0113.png)

### 0x0114–0x011D

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-3.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-5.png)

[0x0114](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0114.png) · [0x0115](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0115.png) · [0x0116](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0116.png) · [0x0117](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0117.png) · [0x0118](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0118.png) · [0x0119](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0119.png) · [0x011A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/011A.png) · [0x011B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/011B.png) · [0x011C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/011C.png) · [0x011D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/011D.png)

### 0x011E–0x0127

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-3.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-6.png)

[0x011E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/011E.png) · [0x011F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/011F.png) · [0x0120](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0120.png) · [0x0121](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0121.png) · [0x0122](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0122.png) · [0x0123](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0123.png) · [0x0124](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0124.png) · [0x0125](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0125.png) · [0x0126](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0126.png) · [0x0127](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0127.png)

### 0x0128–0x0131

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-4.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-7.png)

[0x0128](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0128.png) · [0x0129](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0129.png) · [0x012A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/012A.png) · [0x012B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/012B.png) · [0x012C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/012C.png) · [0x012D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/012D.png) · [0x012E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/012E.png) · [0x012F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/012F.png) · [0x0130](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0130.png) · [0x0131](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0131.png)

### 0x0132–0x013B

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-4.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-8.png)

[0x0132](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0132.png) · [0x0133](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0133.png) · [0x0134](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0134.png) · [0x0135](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0135.png) · [0x0136](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0136.png) · [0x0137](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0137.png) · [0x0138](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0138.png) · [0x0139](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0139.png) · [0x013A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/013A.png) · [0x013B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/013B.png)

### 0x013C–0x0145

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-5.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-9.png)

[0x013C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/013C.png) · [0x013D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/013D.png) · [0x013E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/013E.png) · [0x013F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/013F.png) · [0x0140](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0140.png) · [0x0141](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0141.png) · [0x0142](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0142.png) · [0x0143](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0143.png) · [0x0144](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0144.png) · [0x0145](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0145.png)

### 0x0146–0x014F

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-5.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-10.png)

[0x0146](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0146.png) · [0x0147](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0147.png) · [0x0148](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0148.png) · [0x0149](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0149.png) · [0x014A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/014A.png) · [0x014B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/014B.png) · [0x014C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/014C.png) · [0x014D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/014D.png) · [0x014E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/014E.png) · [0x014F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/014F.png)

### 0x0150–0x0159

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-6.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-11.png)

[0x0150](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0150.png) · [0x0151](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0151.png) · [0x0152](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0152.png) · [0x0153](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0153.png) · [0x0154](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0154.png) · [0x0155](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0155.png) · [0x0156](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0156.png) · [0x0157](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0157.png) · [0x0158](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0158.png) · [0x0159](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0159.png)

### 0x015A–0x0163

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-6.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-12.png)

[0x015A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/015A.png) · [0x015B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/015B.png) · [0x015C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/015C.png) · [0x015D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/015D.png) · [0x015E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/015E.png) · [0x015F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/015F.png) · [0x0160](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0160.png) · [0x0161](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0161.png) · [0x0162](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0162.png) · [0x0163](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0163.png)

### 0x0164–0x016D

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-7.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-13.png)

[0x0164](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0164.png) · [0x0165](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0165.png) · [0x0166](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0166.png) · [0x0167](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0167.png) · [0x0168](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0168.png) · [0x0169](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0169.png) · [0x016A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/016A.png) · [0x016B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/016B.png) · [0x016C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/016C.png) · [0x016D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/016D.png)

### 0x016E–0x0177

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-7.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-14.png)

[0x016E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/016E.png) · [0x016F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/016F.png) · [0x0170](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0170.png) · [0x0171](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0171.png) · [0x0172](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0172.png) · [0x0173](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0173.png) · [0x0174](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0174.png) · [0x0175](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0175.png) · [0x0176](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0176.png) · [0x0177](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0177.png)

### 0x0178–0x0181

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-8.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-15.png)

[0x0178](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0178.png) · [0x0179](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0179.png) · [0x017A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/017A.png) · [0x017B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/017B.png) · [0x017C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/017C.png) · [0x017D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/017D.png) · [0x017E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/017E.png) · [0x017F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/017F.png) · [0x0180](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0180.png) · [0x0181](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0181.png)

### 0x0182–0x018B

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-8.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-16.png)

[0x0182](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0182.png) · [0x0183](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0183.png) · [0x0184](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0184.png) · [0x0185](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0185.png) · [0x0186](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0186.png) · [0x0187](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0187.png) · [0x0188](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0188.png) · [0x0189](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0189.png) · [0x018A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/018A.png) · [0x018B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/018B.png)

### 0x018C–0x0195

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-9.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-17.png)

[0x018C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/018C.png) · [0x018D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/018D.png) · [0x018E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/018E.png) · [0x018F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/018F.png) · [0x0190](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0190.png) · [0x0191](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0191.png) · [0x0192](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0192.png) · [0x0193](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0193.png) · [0x0194](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0194.png) · [0x0195](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0195.png)

### 0x0196–0x019F

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-9.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-18.png)

[0x0196](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0196.png) · [0x0197](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0197.png) · [0x0198](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0198.png) · [0x0199](../../../art/item/00ec-01e5-orthographic-v2/comparisons/0199.png) · [0x019A](../../../art/item/00ec-01e5-orthographic-v2/comparisons/019A.png) · [0x019B](../../../art/item/00ec-01e5-orthographic-v2/comparisons/019B.png) · [0x019C](../../../art/item/00ec-01e5-orthographic-v2/comparisons/019C.png) · [0x019D](../../../art/item/00ec-01e5-orthographic-v2/comparisons/019D.png) · [0x019E](../../../art/item/00ec-01e5-orthographic-v2/comparisons/019E.png) · [0x019F](../../../art/item/00ec-01e5-orthographic-v2/comparisons/019F.png)

### 0x01A0–0x01A9

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-10.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-19.png)

[0x01A0](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A0.png) · [0x01A1](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A1.png) · [0x01A2](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A2.png) · [0x01A3](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A3.png) · [0x01A4](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A4.png) · [0x01A5](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A5.png) · [0x01A6](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A6.png) · [0x01A7](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A7.png) · [0x01A8](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A8.png) · [0x01A9](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01A9.png)

### 0x01AA–0x01B3

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-10.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-20.png)

[0x01AA](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01AA.png) · [0x01AB](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01AB.png) · [0x01AC](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01AC.png) · [0x01AD](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01AD.png) · [0x01AE](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01AE.png) · [0x01AF](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01AF.png) · [0x01B0](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B0.png) · [0x01B1](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B1.png) · [0x01B2](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B2.png) · [0x01B3](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B3.png)

### 0x01B4–0x01BD

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-11.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-21.png)

[0x01B4](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B4.png) · [0x01B5](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B5.png) · [0x01B6](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B6.png) · [0x01B7](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B7.png) · [0x01B8](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B8.png) · [0x01B9](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01B9.png) · [0x01BA](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01BA.png) · [0x01BB](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01BB.png) · [0x01BC](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01BC.png) · [0x01BD](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01BD.png)

### 0x01BE–0x01C7

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-11.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-22.png)

[0x01BE](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01BE.png) · [0x01BF](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01BF.png) · [0x01C0](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C0.png) · [0x01C1](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C1.png) · [0x01C2](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C2.png) · [0x01C3](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C3.png) · [0x01C4](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C4.png) · [0x01C5](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C5.png) · [0x01C6](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C6.png) · [0x01C7](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C7.png)

### 0x01C8–0x01D1

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-12.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-23.png)

[0x01C8](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C8.png) · [0x01C9](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01C9.png) · [0x01CA](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01CA.png) · [0x01CB](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01CB.png) · [0x01CC](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01CC.png) · [0x01CD](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01CD.png) · [0x01CE](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01CE.png) · [0x01CF](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01CF.png) · [0x01D0](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D0.png) · [0x01D1](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D1.png)

### 0x01D2–0x01DB

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-12.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-24.png)

[0x01D2](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D2.png) · [0x01D3](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D3.png) · [0x01D4](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D4.png) · [0x01D5](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D5.png) · [0x01D6](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D6.png) · [0x01D7](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D7.png) · [0x01D8](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D8.png) · [0x01D9](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01D9.png) · [0x01DA](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01DA.png) · [0x01DB](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01DB.png)

### 0x01DC–0x01E5

[原图总览](../../../art/item/00ec-01e5-orthographic-v2/source-13.png) · [四视图](../../../art/item/00ec-01e5-orthographic-v2/four-views-25.png)

[0x01DC](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01DC.png) · [0x01DD](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01DD.png) · [0x01DE](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01DE.png) · [0x01DF](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01DF.png) · [0x01E0](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01E0.png) · [0x01E1](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01E1.png) · [0x01E2](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01E2.png) · [0x01E3](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01E3.png) · [0x01E4](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01E4.png) · [0x01E5](../../../art/item/00ec-01e5-orthographic-v2/comparisons/01E5.png)

## 预览与登记

在仓库根目录提供本地 HTTP 服务，打开 `/tools/item-catalog/orthographic-00ec-01e5/`。预览支持 Graphic、高低模、崭新／陈旧／素模、Hue 和 GLB 下载。运行 `bake.py` 生成图集，`model.mjs` 的 `exportModel` 可导出整件或为 `pack.py` 输出几何，`review.mjs` 生成四视图、素模回投和并排对照。

四个 GLB 按每件 Graphic 登记为 `verifying`，既有候选仍在物品目录。[资产清单](../../../art/item/00ec-01e5-orthographic-v2/manifest.json) · [验收和素模索引](../../../art/item/00ec-01e5-orthographic-v2/verification.json)
