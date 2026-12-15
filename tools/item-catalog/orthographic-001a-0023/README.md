# 0x001A–0x0023 错缝石墙

按[静态物体 3D 建模标准流程](../../../docs/uo-static-item-modeling-workflow.md)逐件读取 MUL 原图、画布与 TileData，保留 1.16 m 格宽、20 Z 高度（2.52 m）及地图格挂点。石墙沿 X 或 Z 格边，单柱和转角的挂接会落在格角。墙厚、不可见的背面砌法和块石局部坡面由原图与格距推定。

- **001A** 为转角石墙，七道砌层使用长短边交替的整块角石，与两侧墙交错相接。**001B–001C** 为两个方向的平墙，独立块石宽度和错缝位置随砌层变化。**001D** 为叠石独立柱。
- **001E–0021** 为带木柱的石墙。两个方向的远端与近端柱在各自正确的格角，沿木柱保留独立木质 PBR。
- **0022–0023** 为两个方向的矩形石窗。浅色窗侧石和窗台由真实几何构成，灰缝内衬绕开窗洞，洞内前后贯通。窗净宽采用约 0.456 m，高约 0.732 m，作为从原图拟定的尺寸。

高模保留不规则石面、小倒角与局部边缘起伏，低模保留七层砌体、交错角石、支承面及窗洞。底色、切线法线及 ORM 按 Graphic 烘焙纹理，两档分别为 1024 px 和 256 px。石材、浅色窗边石和木柱的 Hue 调整各自底色，灰缝及其他 PBR 通道保持稳定。[逐件设计参数](design.json) · [原图总览](../../../art/item/001a-0023-orthographic-v2/source-sheet.png) · [四视图](../../../art/item/001a-0023-orthographic-v2/four-views.png)

## 同视角对照

原图保留游戏精灵明暗。旧版采用原先登记的 `next-100-v1`，旧版和新版都用导出的高模 GLB，并锁定相机、灯位、缩放和挂点。每张对照包含陈旧和崭新两行。

- 转角、平墙和独立柱。[0x001A](../../../art/item/001a-0023-orthographic-v2/comparisons/001A.png) · [0x001B](../../../art/item/001a-0023-orthographic-v2/comparisons/001B.png) · [0x001C](../../../art/item/001a-0023-orthographic-v2/comparisons/001C.png) · [0x001D](../../../art/item/001a-0023-orthographic-v2/comparisons/001D.png)
- 带木柱石墙。[0x001E](../../../art/item/001a-0023-orthographic-v2/comparisons/001E.png) · [0x001F](../../../art/item/001a-0023-orthographic-v2/comparisons/001F.png) · [0x0020](../../../art/item/001a-0023-orthographic-v2/comparisons/0020.png) · [0x0021](../../../art/item/001a-0023-orthographic-v2/comparisons/0021.png)
- 贯通石窗。[0x0022](../../../art/item/001a-0023-orthographic-v2/comparisons/0022.png) · [0x0023](../../../art/item/001a-0023-orthographic-v2/comparisons/0023.png)

从仓库根目录提供 HTTP 服务，打开 `/tools/item-catalog/orthographic-001a-0023/`。可逐件旋转、切换高低模与材质状态、使用 Hue 及下载 GLB。运行 `python3 tools/item-catalog/orthographic-001a-0023/bake.py` 可复烘贴图。每件四个 GLB 保留旧候选并按 Graphic 登记为 `verifying`。[资产清单](../../../art/item/001a-0023-orthographic-v2/manifest.json) · [验收报告](../../../art/item/001a-0023-orthographic-v2/verification.json)
