# 0x0056–0x00EB 建筑与场景构件

本批按[静态物体 3D 建模标准流程](../../../docs/uo-static-item-modeling-workflow.md)读取 150 个 Graphic 的透明原画及 TileData。沿用 1.16 m 的地图格宽，游戏碰撞高和可见模型范围分别记录。遮住的背面、切口深度、拱背厚度和洞穴内部根据原图及同类构件推定。

## 结构与材质

- **0056–0079** 为砖压顶、规整石墙、箭孔、拱件、坡形城垛与塔柱。
- **007A–008F** 为厚石块、整格重石、拱腿、拱头和侧窗。窗洞从两侧检查净空。
- **0090–00A5** 为原木墙和柱。横木用独立圆木，露头使用端面年轮，窗的洞口、窗框和格条使用真实几何。
- **00A6–00C2** 为竖板墙、带横档墙、端柱、低墙及窗墙。板缝、边缘磨损、窗框和竖板颜色按 Graphic 调整。
- **00C3–00EB** 包括控制面板、洞口、青灰石墙、拱件、扶壁和暗门。面板保留彩色按钮，洞口建成有深度的暗洞。暗门以关闭状态交付。

每件都制作高低模、崭新和陈旧两套 PBR。复用按材质族制作的 1024/256 px 图集，各 Graphic 单独设定轮廓、分件、配色和纹样分布。验证 Hue 改变可染面的底色，保留法线及 ORM。凹缝、按钮和暗洞内侧保持各自的固定材质。[设计参数](design.json) · [原图与 TileData 记录](../../../art/item/0056-00eb-orthographic-v2/references.json)

## 逐件对照

两版 3D 共用同一相机、缩放、挂点和灯位。原图保留游戏精灵原有明暗。0056–0068 共 19 件有旧 GLB。0069–00EB 在本地目录没有旧模型，对照页标注「无旧模型」，保留原图和新版。每张成品图都包含崭新和陈旧两种状态。

### 0x0056–0x005F

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-1.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-1.png)

[0x0056](../../../art/item/0056-00eb-orthographic-v2/comparisons/0056.png) · [0x0057](../../../art/item/0056-00eb-orthographic-v2/comparisons/0057.png) · [0x0058](../../../art/item/0056-00eb-orthographic-v2/comparisons/0058.png) · [0x0059](../../../art/item/0056-00eb-orthographic-v2/comparisons/0059.png) · [0x005A](../../../art/item/0056-00eb-orthographic-v2/comparisons/005A.png) · [0x005B](../../../art/item/0056-00eb-orthographic-v2/comparisons/005B.png) · [0x005C](../../../art/item/0056-00eb-orthographic-v2/comparisons/005C.png) · [0x005D](../../../art/item/0056-00eb-orthographic-v2/comparisons/005D.png) · [0x005E](../../../art/item/0056-00eb-orthographic-v2/comparisons/005E.png) · [0x005F](../../../art/item/0056-00eb-orthographic-v2/comparisons/005F.png)

### 0x0060–0x0069

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-1.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-2.png)

[0x0060](../../../art/item/0056-00eb-orthographic-v2/comparisons/0060.png) · [0x0061](../../../art/item/0056-00eb-orthographic-v2/comparisons/0061.png) · [0x0062](../../../art/item/0056-00eb-orthographic-v2/comparisons/0062.png) · [0x0063](../../../art/item/0056-00eb-orthographic-v2/comparisons/0063.png) · [0x0064](../../../art/item/0056-00eb-orthographic-v2/comparisons/0064.png) · [0x0065](../../../art/item/0056-00eb-orthographic-v2/comparisons/0065.png) · [0x0066](../../../art/item/0056-00eb-orthographic-v2/comparisons/0066.png) · [0x0067](../../../art/item/0056-00eb-orthographic-v2/comparisons/0067.png) · [0x0068](../../../art/item/0056-00eb-orthographic-v2/comparisons/0068.png) · [0x0069](../../../art/item/0056-00eb-orthographic-v2/comparisons/0069.png)

### 0x006A–0x0073

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-2.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-3.png)

[0x006A](../../../art/item/0056-00eb-orthographic-v2/comparisons/006A.png) · [0x006B](../../../art/item/0056-00eb-orthographic-v2/comparisons/006B.png) · [0x006C](../../../art/item/0056-00eb-orthographic-v2/comparisons/006C.png) · [0x006D](../../../art/item/0056-00eb-orthographic-v2/comparisons/006D.png) · [0x006E](../../../art/item/0056-00eb-orthographic-v2/comparisons/006E.png) · [0x006F](../../../art/item/0056-00eb-orthographic-v2/comparisons/006F.png) · [0x0070](../../../art/item/0056-00eb-orthographic-v2/comparisons/0070.png) · [0x0071](../../../art/item/0056-00eb-orthographic-v2/comparisons/0071.png) · [0x0072](../../../art/item/0056-00eb-orthographic-v2/comparisons/0072.png) · [0x0073](../../../art/item/0056-00eb-orthographic-v2/comparisons/0073.png)

### 0x0074–0x007D

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-2.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-4.png)

[0x0074](../../../art/item/0056-00eb-orthographic-v2/comparisons/0074.png) · [0x0075](../../../art/item/0056-00eb-orthographic-v2/comparisons/0075.png) · [0x0076](../../../art/item/0056-00eb-orthographic-v2/comparisons/0076.png) · [0x0077](../../../art/item/0056-00eb-orthographic-v2/comparisons/0077.png) · [0x0078](../../../art/item/0056-00eb-orthographic-v2/comparisons/0078.png) · [0x0079](../../../art/item/0056-00eb-orthographic-v2/comparisons/0079.png) · [0x007A](../../../art/item/0056-00eb-orthographic-v2/comparisons/007A.png) · [0x007B](../../../art/item/0056-00eb-orthographic-v2/comparisons/007B.png) · [0x007C](../../../art/item/0056-00eb-orthographic-v2/comparisons/007C.png) · [0x007D](../../../art/item/0056-00eb-orthographic-v2/comparisons/007D.png)

### 0x007E–0x0087

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-3.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-5.png)

[0x007E](../../../art/item/0056-00eb-orthographic-v2/comparisons/007E.png) · [0x007F](../../../art/item/0056-00eb-orthographic-v2/comparisons/007F.png) · [0x0080](../../../art/item/0056-00eb-orthographic-v2/comparisons/0080.png) · [0x0081](../../../art/item/0056-00eb-orthographic-v2/comparisons/0081.png) · [0x0082](../../../art/item/0056-00eb-orthographic-v2/comparisons/0082.png) · [0x0083](../../../art/item/0056-00eb-orthographic-v2/comparisons/0083.png) · [0x0084](../../../art/item/0056-00eb-orthographic-v2/comparisons/0084.png) · [0x0085](../../../art/item/0056-00eb-orthographic-v2/comparisons/0085.png) · [0x0086](../../../art/item/0056-00eb-orthographic-v2/comparisons/0086.png) · [0x0087](../../../art/item/0056-00eb-orthographic-v2/comparisons/0087.png)

### 0x0088–0x0091

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-3.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-6.png)

[0x0088](../../../art/item/0056-00eb-orthographic-v2/comparisons/0088.png) · [0x0089](../../../art/item/0056-00eb-orthographic-v2/comparisons/0089.png) · [0x008A](../../../art/item/0056-00eb-orthographic-v2/comparisons/008A.png) · [0x008B](../../../art/item/0056-00eb-orthographic-v2/comparisons/008B.png) · [0x008C](../../../art/item/0056-00eb-orthographic-v2/comparisons/008C.png) · [0x008D](../../../art/item/0056-00eb-orthographic-v2/comparisons/008D.png) · [0x008E](../../../art/item/0056-00eb-orthographic-v2/comparisons/008E.png) · [0x008F](../../../art/item/0056-00eb-orthographic-v2/comparisons/008F.png) · [0x0090](../../../art/item/0056-00eb-orthographic-v2/comparisons/0090.png) · [0x0091](../../../art/item/0056-00eb-orthographic-v2/comparisons/0091.png)

### 0x0092–0x009B

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-4.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-7.png)

[0x0092](../../../art/item/0056-00eb-orthographic-v2/comparisons/0092.png) · [0x0093](../../../art/item/0056-00eb-orthographic-v2/comparisons/0093.png) · [0x0094](../../../art/item/0056-00eb-orthographic-v2/comparisons/0094.png) · [0x0095](../../../art/item/0056-00eb-orthographic-v2/comparisons/0095.png) · [0x0096](../../../art/item/0056-00eb-orthographic-v2/comparisons/0096.png) · [0x0097](../../../art/item/0056-00eb-orthographic-v2/comparisons/0097.png) · [0x0098](../../../art/item/0056-00eb-orthographic-v2/comparisons/0098.png) · [0x0099](../../../art/item/0056-00eb-orthographic-v2/comparisons/0099.png) · [0x009A](../../../art/item/0056-00eb-orthographic-v2/comparisons/009A.png) · [0x009B](../../../art/item/0056-00eb-orthographic-v2/comparisons/009B.png)

### 0x009C–0x00A5

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-4.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-8.png)

[0x009C](../../../art/item/0056-00eb-orthographic-v2/comparisons/009C.png) · [0x009D](../../../art/item/0056-00eb-orthographic-v2/comparisons/009D.png) · [0x009E](../../../art/item/0056-00eb-orthographic-v2/comparisons/009E.png) · [0x009F](../../../art/item/0056-00eb-orthographic-v2/comparisons/009F.png) · [0x00A0](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A0.png) · [0x00A1](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A1.png) · [0x00A2](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A2.png) · [0x00A3](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A3.png) · [0x00A4](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A4.png) · [0x00A5](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A5.png)

### 0x00A6–0x00AF

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-5.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-9.png)

[0x00A6](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A6.png) · [0x00A7](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A7.png) · [0x00A8](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A8.png) · [0x00A9](../../../art/item/0056-00eb-orthographic-v2/comparisons/00A9.png) · [0x00AA](../../../art/item/0056-00eb-orthographic-v2/comparisons/00AA.png) · [0x00AB](../../../art/item/0056-00eb-orthographic-v2/comparisons/00AB.png) · [0x00AC](../../../art/item/0056-00eb-orthographic-v2/comparisons/00AC.png) · [0x00AD](../../../art/item/0056-00eb-orthographic-v2/comparisons/00AD.png) · [0x00AE](../../../art/item/0056-00eb-orthographic-v2/comparisons/00AE.png) · [0x00AF](../../../art/item/0056-00eb-orthographic-v2/comparisons/00AF.png)

### 0x00B0–0x00B9

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-5.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-10.png)

[0x00B0](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B0.png) · [0x00B1](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B1.png) · [0x00B2](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B2.png) · [0x00B3](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B3.png) · [0x00B4](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B4.png) · [0x00B5](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B5.png) · [0x00B6](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B6.png) · [0x00B7](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B7.png) · [0x00B8](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B8.png) · [0x00B9](../../../art/item/0056-00eb-orthographic-v2/comparisons/00B9.png)

### 0x00BA–0x00C3

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-6.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-11.png)

[0x00BA](../../../art/item/0056-00eb-orthographic-v2/comparisons/00BA.png) · [0x00BB](../../../art/item/0056-00eb-orthographic-v2/comparisons/00BB.png) · [0x00BC](../../../art/item/0056-00eb-orthographic-v2/comparisons/00BC.png) · [0x00BD](../../../art/item/0056-00eb-orthographic-v2/comparisons/00BD.png) · [0x00BE](../../../art/item/0056-00eb-orthographic-v2/comparisons/00BE.png) · [0x00BF](../../../art/item/0056-00eb-orthographic-v2/comparisons/00BF.png) · [0x00C0](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C0.png) · [0x00C1](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C1.png) · [0x00C2](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C2.png) · [0x00C3](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C3.png)

### 0x00C4–0x00CD

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-6.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-12.png)

[0x00C4](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C4.png) · [0x00C5](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C5.png) · [0x00C6](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C6.png) · [0x00C7](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C7.png) · [0x00C8](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C8.png) · [0x00C9](../../../art/item/0056-00eb-orthographic-v2/comparisons/00C9.png) · [0x00CA](../../../art/item/0056-00eb-orthographic-v2/comparisons/00CA.png) · [0x00CB](../../../art/item/0056-00eb-orthographic-v2/comparisons/00CB.png) · [0x00CC](../../../art/item/0056-00eb-orthographic-v2/comparisons/00CC.png) · [0x00CD](../../../art/item/0056-00eb-orthographic-v2/comparisons/00CD.png)

### 0x00CE–0x00D7

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-7.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-13.png)

[0x00CE](../../../art/item/0056-00eb-orthographic-v2/comparisons/00CE.png) · [0x00CF](../../../art/item/0056-00eb-orthographic-v2/comparisons/00CF.png) · [0x00D0](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D0.png) · [0x00D1](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D1.png) · [0x00D2](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D2.png) · [0x00D3](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D3.png) · [0x00D4](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D4.png) · [0x00D5](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D5.png) · [0x00D6](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D6.png) · [0x00D7](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D7.png)

### 0x00D8–0x00E1

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-7.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-14.png)

[0x00D8](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D8.png) · [0x00D9](../../../art/item/0056-00eb-orthographic-v2/comparisons/00D9.png) · [0x00DA](../../../art/item/0056-00eb-orthographic-v2/comparisons/00DA.png) · [0x00DB](../../../art/item/0056-00eb-orthographic-v2/comparisons/00DB.png) · [0x00DC](../../../art/item/0056-00eb-orthographic-v2/comparisons/00DC.png) · [0x00DD](../../../art/item/0056-00eb-orthographic-v2/comparisons/00DD.png) · [0x00DE](../../../art/item/0056-00eb-orthographic-v2/comparisons/00DE.png) · [0x00DF](../../../art/item/0056-00eb-orthographic-v2/comparisons/00DF.png) · [0x00E0](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E0.png) · [0x00E1](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E1.png)

### 0x00E2–0x00EB

[原图总览](../../../art/item/0056-00eb-orthographic-v2/source-8.png) · [四视图](../../../art/item/0056-00eb-orthographic-v2/four-views-15.png)

[0x00E2](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E2.png) · [0x00E3](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E3.png) · [0x00E4](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E4.png) · [0x00E5](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E5.png) · [0x00E6](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E6.png) · [0x00E7](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E7.png) · [0x00E8](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E8.png) · [0x00E9](../../../art/item/0056-00eb-orthographic-v2/comparisons/00E9.png) · [0x00EA](../../../art/item/0056-00eb-orthographic-v2/comparisons/00EA.png) · [0x00EB](../../../art/item/0056-00eb-orthographic-v2/comparisons/00EB.png)

## 预览与登记

从仓库根目录提供 HTTP 服务，打开 `/tools/item-catalog/orthographic-0056-00eb/`。可切换 Graphic、高低模、素模、成品状态和 Hue，并下载单件 GLB。运行 `bake.py` 生成 PBR 图集，`model.mjs` 的 `exportModel` 可导出整件或提供纯几何输入给 `pack.py`，`review.mjs` 保存四视图、素模回投与成品对照。

四个 GLB 按每件 Graphic 登记为 `verifying`，保留已有版本。具体原图来源、图集、碰撞高度和每个候选的校验值见资产清单。[资产清单](../../../art/item/0056-00eb-orthographic-v2/manifest.json) · [验收结果](../../../art/item/0056-00eb-orthographic-v2/verification.json)
