# 0x0024–0x0055 砖石构件

本批按[静态物体 3D 建模标准流程](../../../docs/uo-static-item-modeling-workflow.md)重建 50 个 Graphic。保留原始透明裁框、物品高度、地图挂点和旧的 `next-100-v1` 出品。所有新模型以 1.16 m 为格宽。模型采用地图局部 X、Y 高度、Z，墙面按各自方向沿格边布置。

- **0024–0032** 包括不同高度的粗石简墙、柱和拱件。低墙与压顶以上缘块石反映原图可见形态。
- **0033–0044** 包括全高砖墙、木柱端墙、拱窗、半高砖墙和低墙。面砖采用不同宽度和逐层错缝，矩形格位与拱窗两侧净空都按 2D 结构核对。
- **0045–0049** 为转角拱脚、单边拱脚与悬空拱头。悬空拱头保留世界挂点位置和离地高度，沿内弧设置独立饰砖。实际配套关系和不可见拱背按参考图与同类件拟定。
- **004A–0055** 包括带厚基脚的砖墙、单道和双道压顶、转角压顶与浮雕饰带。压顶的顶面圆润程度、浮雕轮廓和台阶高度按 Graphic 指定。

TileData 高度保留为游戏高度。视觉高度和墙厚从原图按地图投影估算，两者分别写入元数据。高低模共用挂点与主要尺度。灰缝背衬避开窗和拱下净空。高模保留块石小倒角、曲线分段和表面起伏。每件分别调整材质色调、部件贴图分配以及砖块纹样顺序，共用粗石、砖、饰石和木材的 PBR 图集。高低模分别使用 1024 px 和 256 px，各有崭新、陈旧两种状态。Hue 修改石材和木材的底色，保留法线、ORM 和灰缝。

## 四视图和逐件对照

每件两行对照使用旧版与新版导出的高模 GLB，两者共用相机、缩放、地图挂点和灯位。参考精灵保留游戏原有像素和明暗。每批提供原图总览、素模四视图及逐件成品对照。

### 0x0024–0x002D

[原图总览](../../../art/item/0024-0055-orthographic-v2/source-1.png) · [四视图](../../../art/item/0024-0055-orthographic-v2/four-views-1.png)

[0x0024](../../../art/item/0024-0055-orthographic-v2/comparisons/0024.png) · [0x0025](../../../art/item/0024-0055-orthographic-v2/comparisons/0025.png) · [0x0026](../../../art/item/0024-0055-orthographic-v2/comparisons/0026.png) · [0x0027](../../../art/item/0024-0055-orthographic-v2/comparisons/0027.png) · [0x0028](../../../art/item/0024-0055-orthographic-v2/comparisons/0028.png) · [0x0029](../../../art/item/0024-0055-orthographic-v2/comparisons/0029.png) · [0x002A](../../../art/item/0024-0055-orthographic-v2/comparisons/002A.png) · [0x002B](../../../art/item/0024-0055-orthographic-v2/comparisons/002B.png) · [0x002C](../../../art/item/0024-0055-orthographic-v2/comparisons/002C.png) · [0x002D](../../../art/item/0024-0055-orthographic-v2/comparisons/002D.png)

### 0x002E–0x0037

[原图总览](../../../art/item/0024-0055-orthographic-v2/source-2.png) · [四视图](../../../art/item/0024-0055-orthographic-v2/four-views-2.png)

[0x002E](../../../art/item/0024-0055-orthographic-v2/comparisons/002E.png) · [0x002F](../../../art/item/0024-0055-orthographic-v2/comparisons/002F.png) · [0x0030](../../../art/item/0024-0055-orthographic-v2/comparisons/0030.png) · [0x0031](../../../art/item/0024-0055-orthographic-v2/comparisons/0031.png) · [0x0032](../../../art/item/0024-0055-orthographic-v2/comparisons/0032.png) · [0x0033](../../../art/item/0024-0055-orthographic-v2/comparisons/0033.png) · [0x0034](../../../art/item/0024-0055-orthographic-v2/comparisons/0034.png) · [0x0035](../../../art/item/0024-0055-orthographic-v2/comparisons/0035.png) · [0x0036](../../../art/item/0024-0055-orthographic-v2/comparisons/0036.png) · [0x0037](../../../art/item/0024-0055-orthographic-v2/comparisons/0037.png)

### 0x0038–0x0041

[原图总览](../../../art/item/0024-0055-orthographic-v2/source-3.png) · [四视图](../../../art/item/0024-0055-orthographic-v2/four-views-3.png)

[0x0038](../../../art/item/0024-0055-orthographic-v2/comparisons/0038.png) · [0x0039](../../../art/item/0024-0055-orthographic-v2/comparisons/0039.png) · [0x003A](../../../art/item/0024-0055-orthographic-v2/comparisons/003A.png) · [0x003B](../../../art/item/0024-0055-orthographic-v2/comparisons/003B.png) · [0x003C](../../../art/item/0024-0055-orthographic-v2/comparisons/003C.png) · [0x003D](../../../art/item/0024-0055-orthographic-v2/comparisons/003D.png) · [0x003E](../../../art/item/0024-0055-orthographic-v2/comparisons/003E.png) · [0x003F](../../../art/item/0024-0055-orthographic-v2/comparisons/003F.png) · [0x0040](../../../art/item/0024-0055-orthographic-v2/comparisons/0040.png) · [0x0041](../../../art/item/0024-0055-orthographic-v2/comparisons/0041.png)

### 0x0042–0x004B

[原图总览](../../../art/item/0024-0055-orthographic-v2/source-4.png) · [四视图](../../../art/item/0024-0055-orthographic-v2/four-views-4.png)

[0x0042](../../../art/item/0024-0055-orthographic-v2/comparisons/0042.png) · [0x0043](../../../art/item/0024-0055-orthographic-v2/comparisons/0043.png) · [0x0044](../../../art/item/0024-0055-orthographic-v2/comparisons/0044.png) · [0x0045](../../../art/item/0024-0055-orthographic-v2/comparisons/0045.png) · [0x0046](../../../art/item/0024-0055-orthographic-v2/comparisons/0046.png) · [0x0047](../../../art/item/0024-0055-orthographic-v2/comparisons/0047.png) · [0x0048](../../../art/item/0024-0055-orthographic-v2/comparisons/0048.png) · [0x0049](../../../art/item/0024-0055-orthographic-v2/comparisons/0049.png) · [0x004A](../../../art/item/0024-0055-orthographic-v2/comparisons/004A.png) · [0x004B](../../../art/item/0024-0055-orthographic-v2/comparisons/004B.png)

### 0x004C–0x0055

[原图总览](../../../art/item/0024-0055-orthographic-v2/source-5.png) · [四视图](../../../art/item/0024-0055-orthographic-v2/four-views-5.png)

[0x004C](../../../art/item/0024-0055-orthographic-v2/comparisons/004C.png) · [0x004D](../../../art/item/0024-0055-orthographic-v2/comparisons/004D.png) · [0x004E](../../../art/item/0024-0055-orthographic-v2/comparisons/004E.png) · [0x004F](../../../art/item/0024-0055-orthographic-v2/comparisons/004F.png) · [0x0050](../../../art/item/0024-0055-orthographic-v2/comparisons/0050.png) · [0x0051](../../../art/item/0024-0055-orthographic-v2/comparisons/0051.png) · [0x0052](../../../art/item/0024-0055-orthographic-v2/comparisons/0052.png) · [0x0053](../../../art/item/0024-0055-orthographic-v2/comparisons/0053.png) · [0x0054](../../../art/item/0024-0055-orthographic-v2/comparisons/0054.png) · [0x0055](../../../art/item/0024-0055-orthographic-v2/comparisons/0055.png)

## 预览与登记

从仓库根目录提供本地 HTTP 服务，打开 `/tools/item-catalog/orthographic-0024-0055/`。支持逐件旋转、高低模、崭新／陈旧／素模切换、Hue 色值和本机 `hues.mul`，以及下载 GLB。运行 `python3 tools/item-catalog/orthographic-0024-0055/bake.py` 可重新生成两档 PBR 图集。

图集和 GLB 按本地资源约定存放。每个 Graphic 登记四个新 GLB，旧候选保留，状态为 `verifying`。[设计参数](design.json) · [注册清单](../../../art/item/0024-0055-orthographic-v2/manifest.json) · [验收结果与素模索引](../../../art/item/0024-0055-orthographic-v2/verification.json)
