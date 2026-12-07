# 0x0006–0x000F 木墙组件 · 四视图重建

这批 Three.js 候选按[静态物体 3D 建模标准流程](../../../docs/uo-static-item-modeling-workflow.md)制作。逐件保留了 MUL 原图、透明裁框和地图挂点，以同一原点、比例和斜视投影对照原图与素模。

- **0006** 是双向直角墙与共用柱，**0007–0008** 是沿地图 X 和地图 Y 的平墙，**0009** 是同一系列的独立柱。
- **000A–000B** 的柱位于各方向的远端，**000C–000D** 的柱位于连接两道墙的近端。各件使用各自 Graphic 的墙边和端柱位置。
- **000E–000F** 是两个方向的四格窗墙。窗框、中梃和横梃是真实几何。由原图可见的暗色窗格推定为开放式，四格均从前后穿透。

所有构件按地图一格 1.16 m、TileData 20 Z 对应 2.52 m 定标。墙沿格边放置，地图格锚点保留为 GLB 原点，平墙的连续板身齐格。带柱墙的柱体以格角为中心，其截面跨过接合线。板件拼缝由凹进的背板封住，单件与相邻墙的外缘仍能连续拼接。原图可确认板向、横带、钉头和窗格布局，背面做法、板厚、端柱截面和倒角属于推定，记录在 [design.json](design.json)。

## 预览与资料

从仓库根目录提供本地 HTTP 服务，打开 `/tools/item-catalog/orthographic-0006-000f/`。预览可切换 Graphic、高低模、崭新／陈旧／素模，选择 Hue 或读取 `hues.mul`，以及导出当前 GLB。

- [原图总览](../../../art/item/0006-000f-orthographic-v2/source-sheet.png) · [正侧顶底四视图](../../../art/item/0006-000f-orthographic-v2/four-views.png) · [素模回投](../../../art/item/0006-000f-orthographic-v2/reprojection.png)
- [新旧材质并排](../../../art/item/0006-000f-orthographic-v2/materials.png) · [设计及原图来源清单](../../../art/item/0006-000f-orthographic-v2/manifest.json) · [验收结果](../../../art/item/0006-000f-orthographic-v2/verification.json)

高模使用 1024 px 的底色、切线法线和 ORM，低模使用 256 px。两种表面沿用同批次橡木 PBR 来源，分段按实际木纹方向布置坐标。高模增加木件和锻铁钉缘的微倒角，低模保留同样的主要尺寸、板缝和通孔。Hue 作用在木材底色，保留铁钉颜色与木材法线、AO、粗糙度和金属度。四种组合的 GLB 均内嵌贴图，按 Graphic 进入 `verifying`。

## 0x0006 独立材质修订

第三版沿用第二版高低模的顶点位置、法线、落脚与挂点。立板用每块独立的纹样和明度，板缘窄暗带与凹进的深色底板共同形成板缝。横档顺长度画木纹并在磨擦边保留浅色，立柱有沿高度分布的灰褐磨损，锻铁钉以低饱和蓝灰表现磨亮的钉缘。三种木件与铁钉各有专用底色、切线法线和 ORM，保留崭新与陈旧双版本。Hue 只染色可见木面，凹陷板缝和铁钉保留原色。运行 `python3 tools/item-catalog/orthographic-0006-000f/bake-0006.py` 可重烘焙这些以原图为视觉参考独立绘制的贴图。

预览选择 `0x0006` 时可切换新旧材质。两版导出的 GLB 在锁定的正交投影、缩放、挂点和灯位下对照。原图保留原有像素与绘制明暗。[同视角对照](../../../art/item/0006-material-v3/comparison.png) · [材质和几何验收](../../../art/item/0006-material-v3/verification.json)

## 0x0007–0x000F 逐件材质修订

每个 Graphic 单独记录原图中的木色、板缝、横档、柱身或窗框的磨损。按这些参数烘焙底色、切线法线及 ORM，各部位使用独立贴图。`0007–0008` 保留两种朝向的木色差别，`0009` 单独细化柱头与立棱，`000A–000D` 分别调整远端和近端柱与板面的对比。`000E–000F` 为窗框及窗梃另设 PBR，并保留四格贯通。

各件沿用第二版几何、法线与挂点，保留 1024／256 px 两档和崭新／陈旧状态。Hue 只作用于可见木表面的底色。选择任一 Graphic 可切换材质版本和打开对应对照。对照均用两版导出的高模 GLB 且锁定相机、灯位、缩放和地图挂点。[逐件参数](material-profiles.json) · [制作注册清单](../../../art/item/0007-000f-material-v3/manifest.json) · [验收报告](../../../art/item/0007-000f-material-v3/verification.json)

- 平墙与木柱。[0x0007](../../../art/item/0007-000f-material-v3/comparisons/0007.png) · [0x0008](../../../art/item/0007-000f-material-v3/comparisons/0008.png) · [0x0009](../../../art/item/0007-000f-material-v3/comparisons/0009.png)
- 带远端和近端立柱的墙。[0x000A](../../../art/item/0007-000f-material-v3/comparisons/000A.png) · [0x000B](../../../art/item/0007-000f-material-v3/comparisons/000B.png) · [0x000C](../../../art/item/0007-000f-material-v3/comparisons/000C.png) · [0x000D](../../../art/item/0007-000f-material-v3/comparisons/000D.png)
- 四格窗墙。[0x000E](../../../art/item/0007-000f-material-v3/comparisons/000E.png) · [0x000F](../../../art/item/0007-000f-material-v3/comparisons/000F.png)

运行 `python3 tools/item-catalog/orthographic-0006-000f/bake-0007-000f.py` 可按逐件参数重烘焙贴图。每件导出四个材质候选并存入物品目录，审核状态为 `verifying`。
