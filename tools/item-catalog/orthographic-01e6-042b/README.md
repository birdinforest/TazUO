# 0x01E6–0x042B 普通物品模型

本批从普通物品目录按 Graphic 继续选取 550 件。中间的空号和单独登记的装备条目不计入此批。原画、透明裁框、碰撞高度和原有候选来源按 Graphic 保存，并遵循[静态物体 3D 建模流程](../../../docs/uo-static-item-modeling-workflow.md)。保留上一批及全部旧候选。

## 设计与材质

- 建筑件按墙体、梁柱、转角、窗洞和悬空拱头重建。石砖、灰泥、木框、金属面板按原图区分接缝和边缘。
- 帐篷、幕帘、旗布使用独立曲面。洞穴壁以轮廓统计拟定石面起伏和侧向厚度，洞穴地块沿用地图格宽。
- 道具按原图分别构建车身与车轮、画框、甲具、卷轴、小型宝石、骨饰和连接件。挂画的图案以原图构图特征为参考重新绘制。小型斑点按静态道具处理，未假定动效时序。
- 源图能看到的形状优先。背面、厚度、内部接缝、部分饰物与放置点由原图和 TileData 综合推定。

每个 Graphic 保存自己的形状、配色、朝向、绘制挂点和游戏碰撞数据。高低模分别内嵌 1024/256 px 的底色、法线及 ORM。按材质类型复用图集，按 Graphic 调整分件及配色。崭新和陈旧版本共享挂点。Hue 只影响可染面的底色，窗玻璃、固定颜色指示灯和内部暗面保持各自配色。[逐件参数](design.json) · [原图和 TileData 资料](../../../art/item/01e6-042b-orthographic-v2/references.json)

## 原图、旧版和新版对照

本批 10 件有旧版 Skara GLB，两行对照复用这一已存在的版本。其余 540 件保留原图和新版，原旧版栏标明「无旧模型」。两个 3D 模型共用相机、比例、挂点与灯位。原图保留既有精灵明暗。

### 0x01E6–0x01EF

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-1.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-1.png)

[0x01E6](../../../art/item/01e6-042b-orthographic-v2/comparisons/01E6.png) · [0x01E7](../../../art/item/01e6-042b-orthographic-v2/comparisons/01E7.png) · [0x01E8](../../../art/item/01e6-042b-orthographic-v2/comparisons/01E8.png) · [0x01E9](../../../art/item/01e6-042b-orthographic-v2/comparisons/01E9.png) · [0x01EA](../../../art/item/01e6-042b-orthographic-v2/comparisons/01EA.png) · [0x01EB](../../../art/item/01e6-042b-orthographic-v2/comparisons/01EB.png) · [0x01EC](../../../art/item/01e6-042b-orthographic-v2/comparisons/01EC.png) · [0x01ED](../../../art/item/01e6-042b-orthographic-v2/comparisons/01ED.png) · [0x01EE](../../../art/item/01e6-042b-orthographic-v2/comparisons/01EE.png) · [0x01EF](../../../art/item/01e6-042b-orthographic-v2/comparisons/01EF.png)

### 0x01F0–0x01F9

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-1.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-2.png)

[0x01F0](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F0.png) · [0x01F1](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F1.png) · [0x01F2](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F2.png) · [0x01F3](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F3.png) · [0x01F4](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F4.png) · [0x01F5](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F5.png) · [0x01F6](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F6.png) · [0x01F7](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F7.png) · [0x01F8](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F8.png) · [0x01F9](../../../art/item/01e6-042b-orthographic-v2/comparisons/01F9.png)

### 0x01FA–0x0203

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-2.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-3.png)

[0x01FA](../../../art/item/01e6-042b-orthographic-v2/comparisons/01FA.png) · [0x01FB](../../../art/item/01e6-042b-orthographic-v2/comparisons/01FB.png) · [0x01FC](../../../art/item/01e6-042b-orthographic-v2/comparisons/01FC.png) · [0x01FD](../../../art/item/01e6-042b-orthographic-v2/comparisons/01FD.png) · [0x01FE](../../../art/item/01e6-042b-orthographic-v2/comparisons/01FE.png) · [0x01FF](../../../art/item/01e6-042b-orthographic-v2/comparisons/01FF.png) · [0x0200](../../../art/item/01e6-042b-orthographic-v2/comparisons/0200.png) · [0x0201](../../../art/item/01e6-042b-orthographic-v2/comparisons/0201.png) · [0x0202](../../../art/item/01e6-042b-orthographic-v2/comparisons/0202.png) · [0x0203](../../../art/item/01e6-042b-orthographic-v2/comparisons/0203.png)

### 0x0204–0x020D

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-2.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-4.png)

[0x0204](../../../art/item/01e6-042b-orthographic-v2/comparisons/0204.png) · [0x0205](../../../art/item/01e6-042b-orthographic-v2/comparisons/0205.png) · [0x0206](../../../art/item/01e6-042b-orthographic-v2/comparisons/0206.png) · [0x0207](../../../art/item/01e6-042b-orthographic-v2/comparisons/0207.png) · [0x0208](../../../art/item/01e6-042b-orthographic-v2/comparisons/0208.png) · [0x0209](../../../art/item/01e6-042b-orthographic-v2/comparisons/0209.png) · [0x020A](../../../art/item/01e6-042b-orthographic-v2/comparisons/020A.png) · [0x020B](../../../art/item/01e6-042b-orthographic-v2/comparisons/020B.png) · [0x020C](../../../art/item/01e6-042b-orthographic-v2/comparisons/020C.png) · [0x020D](../../../art/item/01e6-042b-orthographic-v2/comparisons/020D.png)

### 0x020F–0x0218

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-3.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-5.png)

[0x020F](../../../art/item/01e6-042b-orthographic-v2/comparisons/020F.png) · [0x0210](../../../art/item/01e6-042b-orthographic-v2/comparisons/0210.png) · [0x0211](../../../art/item/01e6-042b-orthographic-v2/comparisons/0211.png) · [0x0212](../../../art/item/01e6-042b-orthographic-v2/comparisons/0212.png) · [0x0213](../../../art/item/01e6-042b-orthographic-v2/comparisons/0213.png) · [0x0214](../../../art/item/01e6-042b-orthographic-v2/comparisons/0214.png) · [0x0215](../../../art/item/01e6-042b-orthographic-v2/comparisons/0215.png) · [0x0216](../../../art/item/01e6-042b-orthographic-v2/comparisons/0216.png) · [0x0217](../../../art/item/01e6-042b-orthographic-v2/comparisons/0217.png) · [0x0218](../../../art/item/01e6-042b-orthographic-v2/comparisons/0218.png)

### 0x0219–0x0222

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-3.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-6.png)

[0x0219](../../../art/item/01e6-042b-orthographic-v2/comparisons/0219.png) · [0x021A](../../../art/item/01e6-042b-orthographic-v2/comparisons/021A.png) · [0x021B](../../../art/item/01e6-042b-orthographic-v2/comparisons/021B.png) · [0x021C](../../../art/item/01e6-042b-orthographic-v2/comparisons/021C.png) · [0x021D](../../../art/item/01e6-042b-orthographic-v2/comparisons/021D.png) · [0x021E](../../../art/item/01e6-042b-orthographic-v2/comparisons/021E.png) · [0x021F](../../../art/item/01e6-042b-orthographic-v2/comparisons/021F.png) · [0x0220](../../../art/item/01e6-042b-orthographic-v2/comparisons/0220.png) · [0x0221](../../../art/item/01e6-042b-orthographic-v2/comparisons/0221.png) · [0x0222](../../../art/item/01e6-042b-orthographic-v2/comparisons/0222.png)

### 0x0223–0x022C

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-4.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-7.png)

[0x0223](../../../art/item/01e6-042b-orthographic-v2/comparisons/0223.png) · [0x0224](../../../art/item/01e6-042b-orthographic-v2/comparisons/0224.png) · [0x0225](../../../art/item/01e6-042b-orthographic-v2/comparisons/0225.png) · [0x0226](../../../art/item/01e6-042b-orthographic-v2/comparisons/0226.png) · [0x0227](../../../art/item/01e6-042b-orthographic-v2/comparisons/0227.png) · [0x0228](../../../art/item/01e6-042b-orthographic-v2/comparisons/0228.png) · [0x0229](../../../art/item/01e6-042b-orthographic-v2/comparisons/0229.png) · [0x022A](../../../art/item/01e6-042b-orthographic-v2/comparisons/022A.png) · [0x022B](../../../art/item/01e6-042b-orthographic-v2/comparisons/022B.png) · [0x022C](../../../art/item/01e6-042b-orthographic-v2/comparisons/022C.png)

### 0x022D–0x0236

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-4.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-8.png)

[0x022D](../../../art/item/01e6-042b-orthographic-v2/comparisons/022D.png) · [0x022E](../../../art/item/01e6-042b-orthographic-v2/comparisons/022E.png) · [0x022F](../../../art/item/01e6-042b-orthographic-v2/comparisons/022F.png) · [0x0230](../../../art/item/01e6-042b-orthographic-v2/comparisons/0230.png) · [0x0231](../../../art/item/01e6-042b-orthographic-v2/comparisons/0231.png) · [0x0232](../../../art/item/01e6-042b-orthographic-v2/comparisons/0232.png) · [0x0233](../../../art/item/01e6-042b-orthographic-v2/comparisons/0233.png) · [0x0234](../../../art/item/01e6-042b-orthographic-v2/comparisons/0234.png) · [0x0235](../../../art/item/01e6-042b-orthographic-v2/comparisons/0235.png) · [0x0236](../../../art/item/01e6-042b-orthographic-v2/comparisons/0236.png)

### 0x0237–0x0240

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-5.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-9.png)

[0x0237](../../../art/item/01e6-042b-orthographic-v2/comparisons/0237.png) · [0x0238](../../../art/item/01e6-042b-orthographic-v2/comparisons/0238.png) · [0x0239](../../../art/item/01e6-042b-orthographic-v2/comparisons/0239.png) · [0x023A](../../../art/item/01e6-042b-orthographic-v2/comparisons/023A.png) · [0x023B](../../../art/item/01e6-042b-orthographic-v2/comparisons/023B.png) · [0x023C](../../../art/item/01e6-042b-orthographic-v2/comparisons/023C.png) · [0x023D](../../../art/item/01e6-042b-orthographic-v2/comparisons/023D.png) · [0x023E](../../../art/item/01e6-042b-orthographic-v2/comparisons/023E.png) · [0x023F](../../../art/item/01e6-042b-orthographic-v2/comparisons/023F.png) · [0x0240](../../../art/item/01e6-042b-orthographic-v2/comparisons/0240.png)

### 0x0241–0x024A

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-5.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-10.png)

[0x0241](../../../art/item/01e6-042b-orthographic-v2/comparisons/0241.png) · [0x0242](../../../art/item/01e6-042b-orthographic-v2/comparisons/0242.png) · [0x0243](../../../art/item/01e6-042b-orthographic-v2/comparisons/0243.png) · [0x0244](../../../art/item/01e6-042b-orthographic-v2/comparisons/0244.png) · [0x0245](../../../art/item/01e6-042b-orthographic-v2/comparisons/0245.png) · [0x0246](../../../art/item/01e6-042b-orthographic-v2/comparisons/0246.png) · [0x0247](../../../art/item/01e6-042b-orthographic-v2/comparisons/0247.png) · [0x0248](../../../art/item/01e6-042b-orthographic-v2/comparisons/0248.png) · [0x0249](../../../art/item/01e6-042b-orthographic-v2/comparisons/0249.png) · [0x024A](../../../art/item/01e6-042b-orthographic-v2/comparisons/024A.png)

### 0x024B–0x0254

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-6.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-11.png)

[0x024B](../../../art/item/01e6-042b-orthographic-v2/comparisons/024B.png) · [0x024C](../../../art/item/01e6-042b-orthographic-v2/comparisons/024C.png) · [0x024D](../../../art/item/01e6-042b-orthographic-v2/comparisons/024D.png) · [0x024E](../../../art/item/01e6-042b-orthographic-v2/comparisons/024E.png) · [0x024F](../../../art/item/01e6-042b-orthographic-v2/comparisons/024F.png) · [0x0250](../../../art/item/01e6-042b-orthographic-v2/comparisons/0250.png) · [0x0251](../../../art/item/01e6-042b-orthographic-v2/comparisons/0251.png) · [0x0252](../../../art/item/01e6-042b-orthographic-v2/comparisons/0252.png) · [0x0253](../../../art/item/01e6-042b-orthographic-v2/comparisons/0253.png) · [0x0254](../../../art/item/01e6-042b-orthographic-v2/comparisons/0254.png)

### 0x0255–0x025E

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-6.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-12.png)

[0x0255](../../../art/item/01e6-042b-orthographic-v2/comparisons/0255.png) · [0x0256](../../../art/item/01e6-042b-orthographic-v2/comparisons/0256.png) · [0x0257](../../../art/item/01e6-042b-orthographic-v2/comparisons/0257.png) · [0x0258](../../../art/item/01e6-042b-orthographic-v2/comparisons/0258.png) · [0x0259](../../../art/item/01e6-042b-orthographic-v2/comparisons/0259.png) · [0x025A](../../../art/item/01e6-042b-orthographic-v2/comparisons/025A.png) · [0x025B](../../../art/item/01e6-042b-orthographic-v2/comparisons/025B.png) · [0x025C](../../../art/item/01e6-042b-orthographic-v2/comparisons/025C.png) · [0x025D](../../../art/item/01e6-042b-orthographic-v2/comparisons/025D.png) · [0x025E](../../../art/item/01e6-042b-orthographic-v2/comparisons/025E.png)

### 0x025F–0x0268

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-7.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-13.png)

[0x025F](../../../art/item/01e6-042b-orthographic-v2/comparisons/025F.png) · [0x0260](../../../art/item/01e6-042b-orthographic-v2/comparisons/0260.png) · [0x0261](../../../art/item/01e6-042b-orthographic-v2/comparisons/0261.png) · [0x0262](../../../art/item/01e6-042b-orthographic-v2/comparisons/0262.png) · [0x0263](../../../art/item/01e6-042b-orthographic-v2/comparisons/0263.png) · [0x0264](../../../art/item/01e6-042b-orthographic-v2/comparisons/0264.png) · [0x0265](../../../art/item/01e6-042b-orthographic-v2/comparisons/0265.png) · [0x0266](../../../art/item/01e6-042b-orthographic-v2/comparisons/0266.png) · [0x0267](../../../art/item/01e6-042b-orthographic-v2/comparisons/0267.png) · [0x0268](../../../art/item/01e6-042b-orthographic-v2/comparisons/0268.png)

### 0x0269–0x0272

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-7.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-14.png)

[0x0269](../../../art/item/01e6-042b-orthographic-v2/comparisons/0269.png) · [0x026A](../../../art/item/01e6-042b-orthographic-v2/comparisons/026A.png) · [0x026B](../../../art/item/01e6-042b-orthographic-v2/comparisons/026B.png) · [0x026C](../../../art/item/01e6-042b-orthographic-v2/comparisons/026C.png) · [0x026D](../../../art/item/01e6-042b-orthographic-v2/comparisons/026D.png) · [0x026E](../../../art/item/01e6-042b-orthographic-v2/comparisons/026E.png) · [0x026F](../../../art/item/01e6-042b-orthographic-v2/comparisons/026F.png) · [0x0270](../../../art/item/01e6-042b-orthographic-v2/comparisons/0270.png) · [0x0271](../../../art/item/01e6-042b-orthographic-v2/comparisons/0271.png) · [0x0272](../../../art/item/01e6-042b-orthographic-v2/comparisons/0272.png)

### 0x0273–0x027C

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-8.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-15.png)

[0x0273](../../../art/item/01e6-042b-orthographic-v2/comparisons/0273.png) · [0x0274](../../../art/item/01e6-042b-orthographic-v2/comparisons/0274.png) · [0x0275](../../../art/item/01e6-042b-orthographic-v2/comparisons/0275.png) · [0x0276](../../../art/item/01e6-042b-orthographic-v2/comparisons/0276.png) · [0x0277](../../../art/item/01e6-042b-orthographic-v2/comparisons/0277.png) · [0x0278](../../../art/item/01e6-042b-orthographic-v2/comparisons/0278.png) · [0x0279](../../../art/item/01e6-042b-orthographic-v2/comparisons/0279.png) · [0x027A](../../../art/item/01e6-042b-orthographic-v2/comparisons/027A.png) · [0x027B](../../../art/item/01e6-042b-orthographic-v2/comparisons/027B.png) · [0x027C](../../../art/item/01e6-042b-orthographic-v2/comparisons/027C.png)

### 0x027D–0x028E

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-8.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-16.png)

[0x027D](../../../art/item/01e6-042b-orthographic-v2/comparisons/027D.png) · [0x027E](../../../art/item/01e6-042b-orthographic-v2/comparisons/027E.png) · [0x027F](../../../art/item/01e6-042b-orthographic-v2/comparisons/027F.png) · [0x0280](../../../art/item/01e6-042b-orthographic-v2/comparisons/0280.png) · [0x0281](../../../art/item/01e6-042b-orthographic-v2/comparisons/0281.png) · [0x0282](../../../art/item/01e6-042b-orthographic-v2/comparisons/0282.png) · [0x028B](../../../art/item/01e6-042b-orthographic-v2/comparisons/028B.png) · [0x028C](../../../art/item/01e6-042b-orthographic-v2/comparisons/028C.png) · [0x028D](../../../art/item/01e6-042b-orthographic-v2/comparisons/028D.png) · [0x028E](../../../art/item/01e6-042b-orthographic-v2/comparisons/028E.png)

### 0x028F–0x0298

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-9.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-17.png)

[0x028F](../../../art/item/01e6-042b-orthographic-v2/comparisons/028F.png) · [0x0290](../../../art/item/01e6-042b-orthographic-v2/comparisons/0290.png) · [0x0291](../../../art/item/01e6-042b-orthographic-v2/comparisons/0291.png) · [0x0292](../../../art/item/01e6-042b-orthographic-v2/comparisons/0292.png) · [0x0293](../../../art/item/01e6-042b-orthographic-v2/comparisons/0293.png) · [0x0294](../../../art/item/01e6-042b-orthographic-v2/comparisons/0294.png) · [0x0295](../../../art/item/01e6-042b-orthographic-v2/comparisons/0295.png) · [0x0296](../../../art/item/01e6-042b-orthographic-v2/comparisons/0296.png) · [0x0297](../../../art/item/01e6-042b-orthographic-v2/comparisons/0297.png) · [0x0298](../../../art/item/01e6-042b-orthographic-v2/comparisons/0298.png)

### 0x0299–0x02A2

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-9.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-18.png)

[0x0299](../../../art/item/01e6-042b-orthographic-v2/comparisons/0299.png) · [0x029A](../../../art/item/01e6-042b-orthographic-v2/comparisons/029A.png) · [0x029B](../../../art/item/01e6-042b-orthographic-v2/comparisons/029B.png) · [0x029C](../../../art/item/01e6-042b-orthographic-v2/comparisons/029C.png) · [0x029D](../../../art/item/01e6-042b-orthographic-v2/comparisons/029D.png) · [0x029E](../../../art/item/01e6-042b-orthographic-v2/comparisons/029E.png) · [0x029F](../../../art/item/01e6-042b-orthographic-v2/comparisons/029F.png) · [0x02A0](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A0.png) · [0x02A1](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A1.png) · [0x02A2](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A2.png)

### 0x02A3–0x02AC

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-10.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-19.png)

[0x02A3](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A3.png) · [0x02A4](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A4.png) · [0x02A5](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A5.png) · [0x02A6](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A6.png) · [0x02A7](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A7.png) · [0x02A8](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A8.png) · [0x02A9](../../../art/item/01e6-042b-orthographic-v2/comparisons/02A9.png) · [0x02AA](../../../art/item/01e6-042b-orthographic-v2/comparisons/02AA.png) · [0x02AB](../../../art/item/01e6-042b-orthographic-v2/comparisons/02AB.png) · [0x02AC](../../../art/item/01e6-042b-orthographic-v2/comparisons/02AC.png)

### 0x02AD–0x02B6

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-10.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-20.png)

[0x02AD](../../../art/item/01e6-042b-orthographic-v2/comparisons/02AD.png) · [0x02AE](../../../art/item/01e6-042b-orthographic-v2/comparisons/02AE.png) · [0x02AF](../../../art/item/01e6-042b-orthographic-v2/comparisons/02AF.png) · [0x02B0](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B0.png) · [0x02B1](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B1.png) · [0x02B2](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B2.png) · [0x02B3](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B3.png) · [0x02B4](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B4.png) · [0x02B5](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B5.png) · [0x02B6](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B6.png)

### 0x02B7–0x02C0

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-11.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-21.png)

[0x02B7](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B7.png) · [0x02B8](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B8.png) · [0x02B9](../../../art/item/01e6-042b-orthographic-v2/comparisons/02B9.png) · [0x02BA](../../../art/item/01e6-042b-orthographic-v2/comparisons/02BA.png) · [0x02BB](../../../art/item/01e6-042b-orthographic-v2/comparisons/02BB.png) · [0x02BC](../../../art/item/01e6-042b-orthographic-v2/comparisons/02BC.png) · [0x02BD](../../../art/item/01e6-042b-orthographic-v2/comparisons/02BD.png) · [0x02BE](../../../art/item/01e6-042b-orthographic-v2/comparisons/02BE.png) · [0x02BF](../../../art/item/01e6-042b-orthographic-v2/comparisons/02BF.png) · [0x02C0](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C0.png)

### 0x02C1–0x02CA

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-11.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-22.png)

[0x02C1](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C1.png) · [0x02C2](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C2.png) · [0x02C3](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C3.png) · [0x02C4](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C4.png) · [0x02C5](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C5.png) · [0x02C6](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C6.png) · [0x02C7](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C7.png) · [0x02C8](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C8.png) · [0x02C9](../../../art/item/01e6-042b-orthographic-v2/comparisons/02C9.png) · [0x02CA](../../../art/item/01e6-042b-orthographic-v2/comparisons/02CA.png)

### 0x02CB–0x02D4

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-12.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-23.png)

[0x02CB](../../../art/item/01e6-042b-orthographic-v2/comparisons/02CB.png) · [0x02CC](../../../art/item/01e6-042b-orthographic-v2/comparisons/02CC.png) · [0x02CD](../../../art/item/01e6-042b-orthographic-v2/comparisons/02CD.png) · [0x02CE](../../../art/item/01e6-042b-orthographic-v2/comparisons/02CE.png) · [0x02CF](../../../art/item/01e6-042b-orthographic-v2/comparisons/02CF.png) · [0x02D0](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D0.png) · [0x02D1](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D1.png) · [0x02D2](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D2.png) · [0x02D3](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D3.png) · [0x02D4](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D4.png)

### 0x02D5–0x02DE

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-12.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-24.png)

[0x02D5](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D5.png) · [0x02D6](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D6.png) · [0x02D7](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D7.png) · [0x02D8](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D8.png) · [0x02D9](../../../art/item/01e6-042b-orthographic-v2/comparisons/02D9.png) · [0x02DA](../../../art/item/01e6-042b-orthographic-v2/comparisons/02DA.png) · [0x02DB](../../../art/item/01e6-042b-orthographic-v2/comparisons/02DB.png) · [0x02DC](../../../art/item/01e6-042b-orthographic-v2/comparisons/02DC.png) · [0x02DD](../../../art/item/01e6-042b-orthographic-v2/comparisons/02DD.png) · [0x02DE](../../../art/item/01e6-042b-orthographic-v2/comparisons/02DE.png)

### 0x02DF–0x02E8

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-13.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-25.png)

[0x02DF](../../../art/item/01e6-042b-orthographic-v2/comparisons/02DF.png) · [0x02E0](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E0.png) · [0x02E1](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E1.png) · [0x02E2](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E2.png) · [0x02E3](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E3.png) · [0x02E4](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E4.png) · [0x02E5](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E5.png) · [0x02E6](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E6.png) · [0x02E7](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E7.png) · [0x02E8](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E8.png)

### 0x02E9–0x02F2

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-13.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-26.png)

[0x02E9](../../../art/item/01e6-042b-orthographic-v2/comparisons/02E9.png) · [0x02EA](../../../art/item/01e6-042b-orthographic-v2/comparisons/02EA.png) · [0x02EB](../../../art/item/01e6-042b-orthographic-v2/comparisons/02EB.png) · [0x02EC](../../../art/item/01e6-042b-orthographic-v2/comparisons/02EC.png) · [0x02ED](../../../art/item/01e6-042b-orthographic-v2/comparisons/02ED.png) · [0x02EE](../../../art/item/01e6-042b-orthographic-v2/comparisons/02EE.png) · [0x02EF](../../../art/item/01e6-042b-orthographic-v2/comparisons/02EF.png) · [0x02F0](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F0.png) · [0x02F1](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F1.png) · [0x02F2](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F2.png)

### 0x02F3–0x02FC

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-14.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-27.png)

[0x02F3](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F3.png) · [0x02F4](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F4.png) · [0x02F5](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F5.png) · [0x02F6](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F6.png) · [0x02F7](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F7.png) · [0x02F8](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F8.png) · [0x02F9](../../../art/item/01e6-042b-orthographic-v2/comparisons/02F9.png) · [0x02FA](../../../art/item/01e6-042b-orthographic-v2/comparisons/02FA.png) · [0x02FB](../../../art/item/01e6-042b-orthographic-v2/comparisons/02FB.png) · [0x02FC](../../../art/item/01e6-042b-orthographic-v2/comparisons/02FC.png)

### 0x02FD–0x0316

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-14.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-28.png)

[0x02FD](../../../art/item/01e6-042b-orthographic-v2/comparisons/02FD.png) · [0x02FE](../../../art/item/01e6-042b-orthographic-v2/comparisons/02FE.png) · [0x02FF](../../../art/item/01e6-042b-orthographic-v2/comparisons/02FF.png) · [0x0300](../../../art/item/01e6-042b-orthographic-v2/comparisons/0300.png) · [0x030F](../../../art/item/01e6-042b-orthographic-v2/comparisons/030F.png) · [0x0312](../../../art/item/01e6-042b-orthographic-v2/comparisons/0312.png) · [0x0313](../../../art/item/01e6-042b-orthographic-v2/comparisons/0313.png) · [0x0314](../../../art/item/01e6-042b-orthographic-v2/comparisons/0314.png) · [0x0315](../../../art/item/01e6-042b-orthographic-v2/comparisons/0315.png) · [0x0316](../../../art/item/01e6-042b-orthographic-v2/comparisons/0316.png)

### 0x0317–0x0320

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-15.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-29.png)

[0x0317](../../../art/item/01e6-042b-orthographic-v2/comparisons/0317.png) · [0x0318](../../../art/item/01e6-042b-orthographic-v2/comparisons/0318.png) · [0x0319](../../../art/item/01e6-042b-orthographic-v2/comparisons/0319.png) · [0x031A](../../../art/item/01e6-042b-orthographic-v2/comparisons/031A.png) · [0x031B](../../../art/item/01e6-042b-orthographic-v2/comparisons/031B.png) · [0x031C](../../../art/item/01e6-042b-orthographic-v2/comparisons/031C.png) · [0x031D](../../../art/item/01e6-042b-orthographic-v2/comparisons/031D.png) · [0x031E](../../../art/item/01e6-042b-orthographic-v2/comparisons/031E.png) · [0x031F](../../../art/item/01e6-042b-orthographic-v2/comparisons/031F.png) · [0x0320](../../../art/item/01e6-042b-orthographic-v2/comparisons/0320.png)

### 0x0321–0x032A

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-15.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-30.png)

[0x0321](../../../art/item/01e6-042b-orthographic-v2/comparisons/0321.png) · [0x0322](../../../art/item/01e6-042b-orthographic-v2/comparisons/0322.png) · [0x0323](../../../art/item/01e6-042b-orthographic-v2/comparisons/0323.png) · [0x0324](../../../art/item/01e6-042b-orthographic-v2/comparisons/0324.png) · [0x0325](../../../art/item/01e6-042b-orthographic-v2/comparisons/0325.png) · [0x0326](../../../art/item/01e6-042b-orthographic-v2/comparisons/0326.png) · [0x0327](../../../art/item/01e6-042b-orthographic-v2/comparisons/0327.png) · [0x0328](../../../art/item/01e6-042b-orthographic-v2/comparisons/0328.png) · [0x0329](../../../art/item/01e6-042b-orthographic-v2/comparisons/0329.png) · [0x032A](../../../art/item/01e6-042b-orthographic-v2/comparisons/032A.png)

### 0x032B–0x0334

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-16.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-31.png)

[0x032B](../../../art/item/01e6-042b-orthographic-v2/comparisons/032B.png) · [0x032C](../../../art/item/01e6-042b-orthographic-v2/comparisons/032C.png) · [0x032D](../../../art/item/01e6-042b-orthographic-v2/comparisons/032D.png) · [0x032E](../../../art/item/01e6-042b-orthographic-v2/comparisons/032E.png) · [0x032F](../../../art/item/01e6-042b-orthographic-v2/comparisons/032F.png) · [0x0330](../../../art/item/01e6-042b-orthographic-v2/comparisons/0330.png) · [0x0331](../../../art/item/01e6-042b-orthographic-v2/comparisons/0331.png) · [0x0332](../../../art/item/01e6-042b-orthographic-v2/comparisons/0332.png) · [0x0333](../../../art/item/01e6-042b-orthographic-v2/comparisons/0333.png) · [0x0334](../../../art/item/01e6-042b-orthographic-v2/comparisons/0334.png)

### 0x0335–0x033E

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-16.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-32.png)

[0x0335](../../../art/item/01e6-042b-orthographic-v2/comparisons/0335.png) · [0x0336](../../../art/item/01e6-042b-orthographic-v2/comparisons/0336.png) · [0x0337](../../../art/item/01e6-042b-orthographic-v2/comparisons/0337.png) · [0x0338](../../../art/item/01e6-042b-orthographic-v2/comparisons/0338.png) · [0x0339](../../../art/item/01e6-042b-orthographic-v2/comparisons/0339.png) · [0x033A](../../../art/item/01e6-042b-orthographic-v2/comparisons/033A.png) · [0x033B](../../../art/item/01e6-042b-orthographic-v2/comparisons/033B.png) · [0x033C](../../../art/item/01e6-042b-orthographic-v2/comparisons/033C.png) · [0x033D](../../../art/item/01e6-042b-orthographic-v2/comparisons/033D.png) · [0x033E](../../../art/item/01e6-042b-orthographic-v2/comparisons/033E.png)

### 0x033F–0x0348

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-17.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-33.png)

[0x033F](../../../art/item/01e6-042b-orthographic-v2/comparisons/033F.png) · [0x0340](../../../art/item/01e6-042b-orthographic-v2/comparisons/0340.png) · [0x0341](../../../art/item/01e6-042b-orthographic-v2/comparisons/0341.png) · [0x0342](../../../art/item/01e6-042b-orthographic-v2/comparisons/0342.png) · [0x0343](../../../art/item/01e6-042b-orthographic-v2/comparisons/0343.png) · [0x0344](../../../art/item/01e6-042b-orthographic-v2/comparisons/0344.png) · [0x0345](../../../art/item/01e6-042b-orthographic-v2/comparisons/0345.png) · [0x0346](../../../art/item/01e6-042b-orthographic-v2/comparisons/0346.png) · [0x0347](../../../art/item/01e6-042b-orthographic-v2/comparisons/0347.png) · [0x0348](../../../art/item/01e6-042b-orthographic-v2/comparisons/0348.png)

### 0x0349–0x0352

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-17.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-34.png)

[0x0349](../../../art/item/01e6-042b-orthographic-v2/comparisons/0349.png) · [0x034A](../../../art/item/01e6-042b-orthographic-v2/comparisons/034A.png) · [0x034B](../../../art/item/01e6-042b-orthographic-v2/comparisons/034B.png) · [0x034C](../../../art/item/01e6-042b-orthographic-v2/comparisons/034C.png) · [0x034D](../../../art/item/01e6-042b-orthographic-v2/comparisons/034D.png) · [0x034E](../../../art/item/01e6-042b-orthographic-v2/comparisons/034E.png) · [0x034F](../../../art/item/01e6-042b-orthographic-v2/comparisons/034F.png) · [0x0350](../../../art/item/01e6-042b-orthographic-v2/comparisons/0350.png) · [0x0351](../../../art/item/01e6-042b-orthographic-v2/comparisons/0351.png) · [0x0352](../../../art/item/01e6-042b-orthographic-v2/comparisons/0352.png)

### 0x0353–0x035C

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-18.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-35.png)

[0x0353](../../../art/item/01e6-042b-orthographic-v2/comparisons/0353.png) · [0x0354](../../../art/item/01e6-042b-orthographic-v2/comparisons/0354.png) · [0x0355](../../../art/item/01e6-042b-orthographic-v2/comparisons/0355.png) · [0x0356](../../../art/item/01e6-042b-orthographic-v2/comparisons/0356.png) · [0x0357](../../../art/item/01e6-042b-orthographic-v2/comparisons/0357.png) · [0x0358](../../../art/item/01e6-042b-orthographic-v2/comparisons/0358.png) · [0x0359](../../../art/item/01e6-042b-orthographic-v2/comparisons/0359.png) · [0x035A](../../../art/item/01e6-042b-orthographic-v2/comparisons/035A.png) · [0x035B](../../../art/item/01e6-042b-orthographic-v2/comparisons/035B.png) · [0x035C](../../../art/item/01e6-042b-orthographic-v2/comparisons/035C.png)

### 0x035D–0x0366

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-18.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-36.png)

[0x035D](../../../art/item/01e6-042b-orthographic-v2/comparisons/035D.png) · [0x035E](../../../art/item/01e6-042b-orthographic-v2/comparisons/035E.png) · [0x035F](../../../art/item/01e6-042b-orthographic-v2/comparisons/035F.png) · [0x0360](../../../art/item/01e6-042b-orthographic-v2/comparisons/0360.png) · [0x0361](../../../art/item/01e6-042b-orthographic-v2/comparisons/0361.png) · [0x0362](../../../art/item/01e6-042b-orthographic-v2/comparisons/0362.png) · [0x0363](../../../art/item/01e6-042b-orthographic-v2/comparisons/0363.png) · [0x0364](../../../art/item/01e6-042b-orthographic-v2/comparisons/0364.png) · [0x0365](../../../art/item/01e6-042b-orthographic-v2/comparisons/0365.png) · [0x0366](../../../art/item/01e6-042b-orthographic-v2/comparisons/0366.png)

### 0x0367–0x0370

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-19.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-37.png)

[0x0367](../../../art/item/01e6-042b-orthographic-v2/comparisons/0367.png) · [0x0368](../../../art/item/01e6-042b-orthographic-v2/comparisons/0368.png) · [0x0369](../../../art/item/01e6-042b-orthographic-v2/comparisons/0369.png) · [0x036A](../../../art/item/01e6-042b-orthographic-v2/comparisons/036A.png) · [0x036B](../../../art/item/01e6-042b-orthographic-v2/comparisons/036B.png) · [0x036C](../../../art/item/01e6-042b-orthographic-v2/comparisons/036C.png) · [0x036D](../../../art/item/01e6-042b-orthographic-v2/comparisons/036D.png) · [0x036E](../../../art/item/01e6-042b-orthographic-v2/comparisons/036E.png) · [0x036F](../../../art/item/01e6-042b-orthographic-v2/comparisons/036F.png) · [0x0370](../../../art/item/01e6-042b-orthographic-v2/comparisons/0370.png)

### 0x0371–0x037A

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-19.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-38.png)

[0x0371](../../../art/item/01e6-042b-orthographic-v2/comparisons/0371.png) · [0x0372](../../../art/item/01e6-042b-orthographic-v2/comparisons/0372.png) · [0x0373](../../../art/item/01e6-042b-orthographic-v2/comparisons/0373.png) · [0x0374](../../../art/item/01e6-042b-orthographic-v2/comparisons/0374.png) · [0x0375](../../../art/item/01e6-042b-orthographic-v2/comparisons/0375.png) · [0x0376](../../../art/item/01e6-042b-orthographic-v2/comparisons/0376.png) · [0x0377](../../../art/item/01e6-042b-orthographic-v2/comparisons/0377.png) · [0x0378](../../../art/item/01e6-042b-orthographic-v2/comparisons/0378.png) · [0x0379](../../../art/item/01e6-042b-orthographic-v2/comparisons/0379.png) · [0x037A](../../../art/item/01e6-042b-orthographic-v2/comparisons/037A.png)

### 0x037B–0x0384

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-20.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-39.png)

[0x037B](../../../art/item/01e6-042b-orthographic-v2/comparisons/037B.png) · [0x037C](../../../art/item/01e6-042b-orthographic-v2/comparisons/037C.png) · [0x037D](../../../art/item/01e6-042b-orthographic-v2/comparisons/037D.png) · [0x037E](../../../art/item/01e6-042b-orthographic-v2/comparisons/037E.png) · [0x037F](../../../art/item/01e6-042b-orthographic-v2/comparisons/037F.png) · [0x0380](../../../art/item/01e6-042b-orthographic-v2/comparisons/0380.png) · [0x0381](../../../art/item/01e6-042b-orthographic-v2/comparisons/0381.png) · [0x0382](../../../art/item/01e6-042b-orthographic-v2/comparisons/0382.png) · [0x0383](../../../art/item/01e6-042b-orthographic-v2/comparisons/0383.png) · [0x0384](../../../art/item/01e6-042b-orthographic-v2/comparisons/0384.png)

### 0x0385–0x038E

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-20.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-40.png)

[0x0385](../../../art/item/01e6-042b-orthographic-v2/comparisons/0385.png) · [0x0386](../../../art/item/01e6-042b-orthographic-v2/comparisons/0386.png) · [0x0387](../../../art/item/01e6-042b-orthographic-v2/comparisons/0387.png) · [0x0388](../../../art/item/01e6-042b-orthographic-v2/comparisons/0388.png) · [0x0389](../../../art/item/01e6-042b-orthographic-v2/comparisons/0389.png) · [0x038A](../../../art/item/01e6-042b-orthographic-v2/comparisons/038A.png) · [0x038B](../../../art/item/01e6-042b-orthographic-v2/comparisons/038B.png) · [0x038C](../../../art/item/01e6-042b-orthographic-v2/comparisons/038C.png) · [0x038D](../../../art/item/01e6-042b-orthographic-v2/comparisons/038D.png) · [0x038E](../../../art/item/01e6-042b-orthographic-v2/comparisons/038E.png)

### 0x038F–0x0398

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-21.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-41.png)

[0x038F](../../../art/item/01e6-042b-orthographic-v2/comparisons/038F.png) · [0x0390](../../../art/item/01e6-042b-orthographic-v2/comparisons/0390.png) · [0x0391](../../../art/item/01e6-042b-orthographic-v2/comparisons/0391.png) · [0x0392](../../../art/item/01e6-042b-orthographic-v2/comparisons/0392.png) · [0x0393](../../../art/item/01e6-042b-orthographic-v2/comparisons/0393.png) · [0x0394](../../../art/item/01e6-042b-orthographic-v2/comparisons/0394.png) · [0x0395](../../../art/item/01e6-042b-orthographic-v2/comparisons/0395.png) · [0x0396](../../../art/item/01e6-042b-orthographic-v2/comparisons/0396.png) · [0x0397](../../../art/item/01e6-042b-orthographic-v2/comparisons/0397.png) · [0x0398](../../../art/item/01e6-042b-orthographic-v2/comparisons/0398.png)

### 0x0399–0x03A2

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-21.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-42.png)

[0x0399](../../../art/item/01e6-042b-orthographic-v2/comparisons/0399.png) · [0x039A](../../../art/item/01e6-042b-orthographic-v2/comparisons/039A.png) · [0x039B](../../../art/item/01e6-042b-orthographic-v2/comparisons/039B.png) · [0x039C](../../../art/item/01e6-042b-orthographic-v2/comparisons/039C.png) · [0x039D](../../../art/item/01e6-042b-orthographic-v2/comparisons/039D.png) · [0x039E](../../../art/item/01e6-042b-orthographic-v2/comparisons/039E.png) · [0x039F](../../../art/item/01e6-042b-orthographic-v2/comparisons/039F.png) · [0x03A0](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A0.png) · [0x03A1](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A1.png) · [0x03A2](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A2.png)

### 0x03A3–0x03AC

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-22.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-43.png)

[0x03A3](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A3.png) · [0x03A4](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A4.png) · [0x03A5](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A5.png) · [0x03A6](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A6.png) · [0x03A7](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A7.png) · [0x03A8](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A8.png) · [0x03A9](../../../art/item/01e6-042b-orthographic-v2/comparisons/03A9.png) · [0x03AA](../../../art/item/01e6-042b-orthographic-v2/comparisons/03AA.png) · [0x03AB](../../../art/item/01e6-042b-orthographic-v2/comparisons/03AB.png) · [0x03AC](../../../art/item/01e6-042b-orthographic-v2/comparisons/03AC.png)

### 0x03AD–0x03B6

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-22.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-44.png)

[0x03AD](../../../art/item/01e6-042b-orthographic-v2/comparisons/03AD.png) · [0x03AE](../../../art/item/01e6-042b-orthographic-v2/comparisons/03AE.png) · [0x03AF](../../../art/item/01e6-042b-orthographic-v2/comparisons/03AF.png) · [0x03B0](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B0.png) · [0x03B1](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B1.png) · [0x03B2](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B2.png) · [0x03B3](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B3.png) · [0x03B4](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B4.png) · [0x03B5](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B5.png) · [0x03B6](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B6.png)

### 0x03B7–0x03C0

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-23.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-45.png)

[0x03B7](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B7.png) · [0x03B8](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B8.png) · [0x03B9](../../../art/item/01e6-042b-orthographic-v2/comparisons/03B9.png) · [0x03BA](../../../art/item/01e6-042b-orthographic-v2/comparisons/03BA.png) · [0x03BB](../../../art/item/01e6-042b-orthographic-v2/comparisons/03BB.png) · [0x03BC](../../../art/item/01e6-042b-orthographic-v2/comparisons/03BC.png) · [0x03BD](../../../art/item/01e6-042b-orthographic-v2/comparisons/03BD.png) · [0x03BE](../../../art/item/01e6-042b-orthographic-v2/comparisons/03BE.png) · [0x03BF](../../../art/item/01e6-042b-orthographic-v2/comparisons/03BF.png) · [0x03C0](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C0.png)

### 0x03C1–0x03CA

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-23.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-46.png)

[0x03C1](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C1.png) · [0x03C2](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C2.png) · [0x03C3](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C3.png) · [0x03C4](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C4.png) · [0x03C5](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C5.png) · [0x03C6](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C6.png) · [0x03C7](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C7.png) · [0x03C8](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C8.png) · [0x03C9](../../../art/item/01e6-042b-orthographic-v2/comparisons/03C9.png) · [0x03CA](../../../art/item/01e6-042b-orthographic-v2/comparisons/03CA.png)

### 0x03CB–0x03D4

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-24.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-47.png)

[0x03CB](../../../art/item/01e6-042b-orthographic-v2/comparisons/03CB.png) · [0x03CC](../../../art/item/01e6-042b-orthographic-v2/comparisons/03CC.png) · [0x03CD](../../../art/item/01e6-042b-orthographic-v2/comparisons/03CD.png) · [0x03CE](../../../art/item/01e6-042b-orthographic-v2/comparisons/03CE.png) · [0x03CF](../../../art/item/01e6-042b-orthographic-v2/comparisons/03CF.png) · [0x03D0](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D0.png) · [0x03D1](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D1.png) · [0x03D2](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D2.png) · [0x03D3](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D3.png) · [0x03D4](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D4.png)

### 0x03D5–0x03DE

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-24.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-48.png)

[0x03D5](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D5.png) · [0x03D6](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D6.png) · [0x03D7](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D7.png) · [0x03D8](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D8.png) · [0x03D9](../../../art/item/01e6-042b-orthographic-v2/comparisons/03D9.png) · [0x03DA](../../../art/item/01e6-042b-orthographic-v2/comparisons/03DA.png) · [0x03DB](../../../art/item/01e6-042b-orthographic-v2/comparisons/03DB.png) · [0x03DC](../../../art/item/01e6-042b-orthographic-v2/comparisons/03DC.png) · [0x03DD](../../../art/item/01e6-042b-orthographic-v2/comparisons/03DD.png) · [0x03DE](../../../art/item/01e6-042b-orthographic-v2/comparisons/03DE.png)

### 0x03DF–0x03E8

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-25.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-49.png)

[0x03DF](../../../art/item/01e6-042b-orthographic-v2/comparisons/03DF.png) · [0x03E0](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E0.png) · [0x03E1](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E1.png) · [0x03E2](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E2.png) · [0x03E3](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E3.png) · [0x03E4](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E4.png) · [0x03E5](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E5.png) · [0x03E6](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E6.png) · [0x03E7](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E7.png) · [0x03E8](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E8.png)

### 0x03E9–0x03F2

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-25.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-50.png)

[0x03E9](../../../art/item/01e6-042b-orthographic-v2/comparisons/03E9.png) · [0x03EA](../../../art/item/01e6-042b-orthographic-v2/comparisons/03EA.png) · [0x03EB](../../../art/item/01e6-042b-orthographic-v2/comparisons/03EB.png) · [0x03EC](../../../art/item/01e6-042b-orthographic-v2/comparisons/03EC.png) · [0x03ED](../../../art/item/01e6-042b-orthographic-v2/comparisons/03ED.png) · [0x03EE](../../../art/item/01e6-042b-orthographic-v2/comparisons/03EE.png) · [0x03EF](../../../art/item/01e6-042b-orthographic-v2/comparisons/03EF.png) · [0x03F0](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F0.png) · [0x03F1](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F1.png) · [0x03F2](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F2.png)

### 0x03F3–0x03FC

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-26.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-51.png)

[0x03F3](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F3.png) · [0x03F4](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F4.png) · [0x03F5](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F5.png) · [0x03F6](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F6.png) · [0x03F7](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F7.png) · [0x03F8](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F8.png) · [0x03F9](../../../art/item/01e6-042b-orthographic-v2/comparisons/03F9.png) · [0x03FA](../../../art/item/01e6-042b-orthographic-v2/comparisons/03FA.png) · [0x03FB](../../../art/item/01e6-042b-orthographic-v2/comparisons/03FB.png) · [0x03FC](../../../art/item/01e6-042b-orthographic-v2/comparisons/03FC.png)

### 0x03FD–0x040D

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-26.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-52.png)

[0x03FD](../../../art/item/01e6-042b-orthographic-v2/comparisons/03FD.png) · [0x03FE](../../../art/item/01e6-042b-orthographic-v2/comparisons/03FE.png) · [0x03FF](../../../art/item/01e6-042b-orthographic-v2/comparisons/03FF.png) · [0x0400](../../../art/item/01e6-042b-orthographic-v2/comparisons/0400.png) · [0x0401](../../../art/item/01e6-042b-orthographic-v2/comparisons/0401.png) · [0x0402](../../../art/item/01e6-042b-orthographic-v2/comparisons/0402.png) · [0x040A](../../../art/item/01e6-042b-orthographic-v2/comparisons/040A.png) · [0x040B](../../../art/item/01e6-042b-orthographic-v2/comparisons/040B.png) · [0x040C](../../../art/item/01e6-042b-orthographic-v2/comparisons/040C.png) · [0x040D](../../../art/item/01e6-042b-orthographic-v2/comparisons/040D.png)

### 0x040E–0x0417

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-27.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-53.png)

[0x040E](../../../art/item/01e6-042b-orthographic-v2/comparisons/040E.png) · [0x040F](../../../art/item/01e6-042b-orthographic-v2/comparisons/040F.png) · [0x0410](../../../art/item/01e6-042b-orthographic-v2/comparisons/0410.png) · [0x0411](../../../art/item/01e6-042b-orthographic-v2/comparisons/0411.png) · [0x0412](../../../art/item/01e6-042b-orthographic-v2/comparisons/0412.png) · [0x0413](../../../art/item/01e6-042b-orthographic-v2/comparisons/0413.png) · [0x0414](../../../art/item/01e6-042b-orthographic-v2/comparisons/0414.png) · [0x0415](../../../art/item/01e6-042b-orthographic-v2/comparisons/0415.png) · [0x0416](../../../art/item/01e6-042b-orthographic-v2/comparisons/0416.png) · [0x0417](../../../art/item/01e6-042b-orthographic-v2/comparisons/0417.png)

### 0x0418–0x0421

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-27.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-54.png)

[0x0418](../../../art/item/01e6-042b-orthographic-v2/comparisons/0418.png) · [0x0419](../../../art/item/01e6-042b-orthographic-v2/comparisons/0419.png) · [0x041A](../../../art/item/01e6-042b-orthographic-v2/comparisons/041A.png) · [0x041B](../../../art/item/01e6-042b-orthographic-v2/comparisons/041B.png) · [0x041C](../../../art/item/01e6-042b-orthographic-v2/comparisons/041C.png) · [0x041D](../../../art/item/01e6-042b-orthographic-v2/comparisons/041D.png) · [0x041E](../../../art/item/01e6-042b-orthographic-v2/comparisons/041E.png) · [0x041F](../../../art/item/01e6-042b-orthographic-v2/comparisons/041F.png) · [0x0420](../../../art/item/01e6-042b-orthographic-v2/comparisons/0420.png) · [0x0421](../../../art/item/01e6-042b-orthographic-v2/comparisons/0421.png)

### 0x0422–0x042B

[原图总览](../../../art/item/01e6-042b-orthographic-v2/source-28.png) · [四视图](../../../art/item/01e6-042b-orthographic-v2/four-views-55.png)

[0x0422](../../../art/item/01e6-042b-orthographic-v2/comparisons/0422.png) · [0x0423](../../../art/item/01e6-042b-orthographic-v2/comparisons/0423.png) · [0x0424](../../../art/item/01e6-042b-orthographic-v2/comparisons/0424.png) · [0x0425](../../../art/item/01e6-042b-orthographic-v2/comparisons/0425.png) · [0x0426](../../../art/item/01e6-042b-orthographic-v2/comparisons/0426.png) · [0x0427](../../../art/item/01e6-042b-orthographic-v2/comparisons/0427.png) · [0x0428](../../../art/item/01e6-042b-orthographic-v2/comparisons/0428.png) · [0x0429](../../../art/item/01e6-042b-orthographic-v2/comparisons/0429.png) · [0x042A](../../../art/item/01e6-042b-orthographic-v2/comparisons/042A.png) · [0x042B](../../../art/item/01e6-042b-orthographic-v2/comparisons/042B.png)

## 预览与登记

在 TazUO 根目录提供本地 HTTP 服务，打开 `/tools/item-catalog/orthographic-01e6-042b/`。可选择 Graphic、高低模、崭新／陈旧／素模，使用 Hue 色值或读取本机色表，以及下载 GLB。运行 `bake.py` 生成图集，`model.mjs` 导出成品或纯几何，`pack.py` 给纯几何内嵌贴图。 `review.mjs` 保存四视图、素模回投和成品对照。

四个 GLB 按每件 Graphic 登记为 `verifying`。[资产清单](../../../art/item/01e6-042b-orthographic-v2/manifest.json) · [验收结果与素模索引](../../../art/item/01e6-042b-orthographic-v2/verification.json)
