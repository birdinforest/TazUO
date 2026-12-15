# Skara 木瓦屋 · Three.js 构件原型

## 主游戏视口导入

`output/skara-wall-entrance-details.glb` 是当前客户端导入的来源。在装有 NumPy 和 Pillow 的 Python 环境中执行 `python3 export-client-house.py`，将七个 GLB 顶层分组、材质贴图与室内烛台位置转为 `src/ClassicUO.Client/Data/SkaraHybridLab/House/` 的客户端资源。顶点转换使用地图 0 的 X 6906–6923、Y 224–234 和游戏的 8 Z 单位高度比例。重新导出模型后必须重跑转换并核对 `house.json` 的 SHA-256。

模型打开时，现有的原版／高清世界对照分割滑杆左侧显示 2D 房屋、右侧显示 3D 房屋；两边随玩家 Z 高度同步切换 G 和 1 层。关闭对照时，Skara HD 材质开关控制是否显示 3D 房屋。角色仍使用原地图楼梯与服务器移动规则；客户端没有复制或修改地图静态记录。两层各取三处原模型烛台位置作暖色局部灯光，另继续接收场景方向光。原 GLB 顶点色和玻璃半透明效果在当前原生材质路径中尚未完全重现。

在本目录运行 `npm ci` 和 `npm run preview`，然后打开 <http://127.0.0.1:4175/>。浏览器需要支持 WebGL 2。

[整屋 GLB](output/skara-timber-house-v2.glb) · [构件库 GLB](output/skara-building-kit.glb) · [整屋预览截图](output/preview-v2.png)

- **整屋**展示装配后的 5×4 格样屋。**拆解**分开屋顶、四面墙与地板。**室内**移开屋顶并向内打开门扇。
- **单件**按右侧下拉菜单查看构件与素材来源。页面可导出当前选中的构件、整套构件库或装配完成的房屋。构件库的每个顶层子节点是一个可单独使用的模块。
- 首版的贴面方案可通过 [v1 GLB](output/skara-timber-house.glb) 对照。

## 构件与拼法

- 立柱、横梁、左右斜撑和灰泥填芯分开建模。窗墙留出真实窗洞，窗框内部为木格和 12 块半透明玻璃，门扇由木板、横档、铁件组成，并有单独的铰链节点。
- 屋顶由两坡、屋脊、檐板、椽条和三种轮廓的木瓦组成。每一行错缝铺设，向檐口的前缘盖住下一行。山墙沿两坡裁切逐根竖板。
- 石基和台阶逐块组成。地板每格五块木板，以 5×4 格铺设。
- 样屋使用自定义平面。屋面坡度参考 SkaraHD 木瓦的分面法线，模型使用 Three.js 的 Y 向上坐标。

## 高清材质

墙体起点为 `0x0133`、`0x0130`、`0x012E` 与 `0x0156`，两坡取自 `0x05CF` 和 `0x05D0`，石材取自 `0x001F`，木作参考 `0x0720`。原版取自相邻 UO-Memento 工作区的 Skara 资源目录。4× 源图来自本仓库的 SkaraHD 包。

`bake-textures.py` 先按原版四边形展开 SkaraHD 贴图。`bake-component-textures.py` 从展开图截取材质，对中低频色彩做约束，按材质重新绘制灰泥颗粒、石材凹点和顺纹纤维。铁件材质单独生成。8 套 384–768 px 的底色、切线空间法线和 ORM 贴图写入 `assets/components/`。源精灵里木梁、窗棂和瓦缝的明暗由几何和场景灯光接管。

预览纹理均已生成。重新烘焙需在安装 Pillow 与 NumPy 的 Python 环境中运行：

```sh
python bake-textures.py --catalog /path/to/UO-Memento/art/skara-resource-catalog
python bake-component-textures.py
```

## 地图建筑对照

打开 <http://127.0.0.1:4175/map.html>。两侧共用地图投影、中心点与缩放。拖动任一视口可同步平移。使用「屋顶」查看二层结构，打开「地图锚点」可在两侧定位相同的静态实例。

[整屋细节对照](output/map-detail-compare.png) · [窗框放大](output/map-window-frames.png) · [移除屋顶](output/map-detail-cutaway.png) · [材质调整前](output/map-compare.png) · [地图实例与 Graphic 映射](assets/map-building/building.json)

- 选区为 TazUO 开发配置所用的 Lodor 地图 0，X 6906–6923、Y 224–234。由 `staidx0.mul` 和 `statics0.mul` 按矩形读取建筑结构白名单，得到 35 种 Graphic、752 条实例。其中有 170 条坡瓦或脊瓦、280 条地板和 156 条石基记录。数据保留各条实例的 X、Y、Z、Hue 和文件偏移，图形高度来自 `tiledata.mul`。
- 左侧的 Three.js 精灵层从原始 `art.mul` 解码；染色取 `hues.mul` 色表，绘制锚点和深度参考 TazUO 的静态绘制路径。画面用于离线结构对照，场景只包含选中建筑的结构图形。
- 右侧逐条选择 3D 构件。地图记录没有单独的旋转字段，墙轴、斜撑、角件、屋坡和石阶朝向由 Graphic 规则确定。屋坡从相邻记录每格 3 Z 的高度差建立。墙厚、檐口、瓦片厚度和柱脚偏移为几何拟合量。
- 3D 正交相机校准到地图投影 `((X−Y)×22, (X+Y)×22−Z×4)`。实例原点的投影逐条核对。两侧材质和光照独立，3D 侧的石阶染色为近似，室内陈设、地形、动态物件和场景光照未纳入这次对照。

重新提取时，将本机 TazUO 配置中的 `ultimaonlinedirectory` 传给脚本。提取以只读方式打开原资源，输出文件自带输入文件的 SHA-256：

```sh
python extract-map-building.py --data "/path/to/Client/Data Files"
```

### 原版材质细节

地图对照的 3D 侧使用地板 `0x04AB`、灰泥 `0x0203`、墙角石 `0x0205`、基石 `0x0750`、窗格及两种木瓦的取样贴图。材质图保留原图的深浅纹理和瓦片前缘磨痕。窗格亮纹来自材质，窗框、石缝和瓦片搭接由几何表现。每格主要屋坡按原图中的两片宽、三排高铺设，石阶横向拆成两块。右侧保持实时光照，两侧继续使用同一地图相机。

修改建筑精灵取样后，运行 `python bake-map-style.py` 生成地图对照专用的底色和法线贴图。

墙洞按 `0x0207` 和 `0x020A` 的轮廓制作双面斜切洞壁与浅色石窗台。墙间石砖按 Graphic 做五层错缝。上层 `0x0156`、`0x0157` 窗使用四列三排窗格、对应偏移、镜像通高边柱和分层木窗框。直跑石阶 `0x0752` 得到一整块的顶阶与分块下阶，端头 `0x0756`、`0x0757` 分别向两侧降级。踏面贴图采自原色和 Hue 2915 两种石阶精灵。

## 高清材质与可移动光源

[新版 PBR 预览](http://127.0.0.1:4175/map-pbr.html) · [保留版同视角对照](http://127.0.0.1:4175/map.html) · [对称正面与入口](output/map-pbr-symmetric-front.png) · [近景材质](output/map-pbr-closeup.png)

新版继续读相同的地图记录，并使用同一套窗框、墙面、石阶和屋顶构件。10 套 768 × 1152 贴图单独写入 `assets/map-building/pbr/`。原样式贴图提供配色、瓦唇和窗玻璃高光，新加入木纤维、石材凹点和灰泥颗粒。底色使用 sRGB，切线空间法线与 ORM 使用线性空间。ORM 的 R、G、B 通道分别是局部遮蔽、粗糙度和金属度。石、木、灰泥与玻璃均为非金属，玻璃另有反射层。

预览支持绕建筑旋转、缩放和移除屋顶。「移动光源」模式下，拖动调整聚光灯方位与仰角。右侧滑块也可调节方位、仰角和强度，「环绕」可连续移动光源。两种拖动模式可独立复位。PBR 材质适用于独立 Three.js 预览。

重新生成 PBR 贴图时，在装有 Pillow 与 NumPy 的 Python 环境中运行 `python bake-map-pbr.py`。

### 可旋转建筑结构与近景采样

PBR 预览以地图屋坡的实际平面补齐两端山墙和侧墙檐口，替换成连续屋面基层，加入椽条、楼板边梁和入口木门。楼板保留地图中原有的楼梯洞口，并分离同高的石基与木板。新增的山墙木构和门是根据现有结构补建的几何，只用于可旋转的版本。

灰泥与石材按世界尺度连续铺设，木梁按构件长轴排纹，瓦片横向错开木纹并保留檐口方向的磨痕。可将指针放在窗框或瓦面上再滚轮靠近。

「正面」将相机对准入口中线。PBR 模型沿该中线对称重排屋脊、两坡、山墙和正面配件。原地图两侧的屋瓦条带数量不同，保留版对照仍按原地图布局重放。

### 扫描 PBR 材质

[室外侧光近景](output/map-pbr-scanned-closeup.png) · [整栋建筑](output/map-pbr-scanned-house.png)

PBR 预览的灰泥、木框与地板、基石与台阶、墙角砂岩改用四套 Poly Haven CC0 扫描素材。底色按原 Skara 材质的色调重新校准。法线采用 OpenGL 切线方向，粗糙度和局部遮蔽保留扫描变化。橡木和地板共享木材的法线及 ORM。石阶、染色石阶和基石共享石材微表面数据，并分别使用自己的底色。

- 灰泥。[Grey Plaster 03](https://polyhaven.com/a/grey_plaster_03)
- 木梁、窗框、木门和木地板。[Fine Grained Wood](https://polyhaven.com/a/fine_grained_wood)
- 石基和两种石阶。[Rock 01](https://polyhaven.com/a/rock_01)
- 墙角砂岩。[Sandstone Cracks](https://polyhaven.com/a/sandstone_cracks)

桌面预览载入 2048 × 2048 原生分辨率，小屏幕载入 1024 × 1024。新图集位于 `assets/map-building/pbr-scans/`。法线与 ORM 使用无损 WebP 存储，底色使用高质量 WebP。源文件 URL 和校验值记录在 `skara-scan-sources.json`；用 `python bake-map-scans.py --cache /path/to/scan-cache` 可重新生成。

「入口近景」将相机对准门墙与台阶，「侧光检查」把光源移到低角度，便于查看颗粒、木纹以及高光变化。

## 两层室内重建

在 [Three.js 预览](http://127.0.0.1:4175/map-pbr.html) 切换「整栋」「第 1 层」和「G 层」。预览默认打开第 1 层，可以拖动旋转、滚轮缩放并移动光源。

第 1 层按图 1 布置床、书柜、蓝地毯、长桌和楼梯栏杆。G 层按图 2 布置书店隔墙、内门、石楼梯、书柜、展台和红地毯。地图静态记录用于定位建筑、楼梯与可核对的家具。家具厚度、织物和装饰细节按截图估算。人物与动物均已排除。

[第 1 层](output/map-furnished-level-1.png) · [G 层](output/map-furnished-ground.png) · [整栋](output/map-furnished-whole.png) · [完整 GLB](output/skara-furnished-house.glb)

「导出 GLB」会导出两层室内、外墙及屋顶，包括当前视图隐藏的楼层。导出贴图上限为 1024 × 1024。

### 室内材质细化

木地板按原图校准综合色调，沿板长铺木纹。板缝有单独的暗色承托面，避免露出楼板下方。墙体灰泥、窗框与石阶从已有 CC0 扫描衍生，并补上砂粒、木孔和石面微起伏。地毯织纹、床罩暗纹、亚麻、书皮和铸铜氧化层按截图中的颜色与材质重绘。

用 `python bake-interior-surfaces.py` 从本目录已有的 2K 扫描底图重新生成材质，用 `python bake-interior-textiles.py` 重新生成两张地毯及其数据图。预览可在「表面贴图」中检查底色、切线法线和 ORM。桌面载入 2K 结构及家具表面贴图，窄屏载入 1K，地毯保持原生 768 × 1152。

[第 1 层近景](output/map-textured-upper-close.png) · [G 层近景](output/map-textured-ground-close.png) · [新版 GLB](output/skara-textured-house.glb)

### 老家具与建筑风化

木材使用较低的镜面反射和较高的粗糙度。底色及切线法线表现木节、包浆和细裂，桌板沿长轴拼接。灰泥增加局部剥蚀，石阶保留磨平的高点，黄铜使用不均匀的氧化粗糙度。

Three.js 预览使用可移动的暖色主光、偏冷的天空补光，以及随楼层显示的局部烛光。默认灯位与「侧光检查」可用于同机位对比明暗和表面起伏。GLB 导出模型和 PBR 材质，场景光源由查看器提供。

[第 1 层近景](output/map-aged-upper-close.png) · [G 层侧光](output/map-aged-ground-raking.png) · [老化版 GLB](output/skara-aged-house.glb)

### 构件几何重做

可旋转版在合批前重建构件网格。灰泥墙有不平的表面和磨蚀边缘，石阶在保留平整踏面的同时重塑踏口和立边，木梁、窗框、地板和屋瓦使用不同尺度的倒角和凹损。墙脚积灰及磨损边缘使用顶点颜色，随模型一并导出。

家具补上可见的木销、横撑、柜脚、把手背板和箱带铆钉。床罩沿两边下垂，书架上的书本略有错落，地毯边缘和流苏不再完全平齐。建筑与家具仍按已有 Skara 布局摆放。

[第 1 层近景](output/map-remodeled-level-1.png) · [G 层侧光](output/map-remodeled-ground.png) · [入口近景](output/map-remodeled-entry.png) · [重做版 GLB](output/skara-weathered-model.glb)

### 原图同机位对照

G 层和第 1 层分别在原图的像素尺寸下渲染，沿用 Ultima Online 的正交投影。用后墙交点及两条 16 格与 9 格墙边作为配准基准，每格在屏幕两个轴方向各走 64 像素。原图、保留版与调整版用同一裁框对照。3D 场景使用中性地面，人物与动物仍排除。

- [第 1 层对照（1742 × 1716，每栏）](output/skara-reference-comparison-upper.png) · [固定机位](http://127.0.0.1:4175/map-pbr.html?reference=upper)
- [G 层对照（1884 × 1758，每栏）](output/skara-reference-comparison-ground.png) · [固定机位](http://127.0.0.1:4175/map-pbr.html?reference=ground)
- [调整后的完整 GLB](output/skara-reference-matched.glb) · [保留版 GLB](output/skara-weathered-model.glb) · [保留版的可运行源码和素材](output/skara-weathered-source.tar.gz)

根据配准图缩小地毯，校正 G 层红毯中心，补上分节墙顶压条和楼下浅色石灰墙帽。室内宽阶踏口按不等宽石块错缝，石材加强了粗粒和矿物色差。家具以旧橡木保留低反光，桌面与书柜顶的橡木稍浅，床罩延长垂边并调成较灰的蓝绿。墙和家具底色仍由相同的预览灯位照亮。

保留版源码压缩包可解开后运行 `npm ci` 和 `npm run preview`。如已有预览使用 4175，可用 `HOUSE_PREVIEW_PORT=4176 npm run preview` 并在 4176 打开 `/map-pbr.html`。

### 地板与石阶复校

两层木地板使用更深的棕色底色，降低木节、斑驳和法线的强度，保留顺板长的纹理。较宽的板缝、较暗的板边和沉下去的垫层一起形成清楚的接缝，沿用两层原有的铺板范围和楼梯开口。室内石阶使用较亮的踏面和较暗的立面，踏口下方另有顶点阴影，沿用错缝石块与各自的 Hue 材质。

对照继续沿用固定机位、原图像素尺寸和同一灯位。三栏依次为原图、上一版、地板与石阶调整后。

[第 1 层](output/skara-floor-steps-comparison-upper.png) · [G 层](output/skara-floor-steps-comparison-ground.png) · [新版 GLB](output/skara-floor-and-stairs.glb)

### 灰泥与木框复校

灰泥底色提高亮度，以多尺度石灰斑融合原有扫描底纹。砂眼、浅剥落和局部墙脚潮痕分别控制，色斑只在底色中表现。木框使用沿构件棱线的窄倒角和断续浅色磨损，保留木面原有纹理。门窗轮廓与墙体开口沿用之前的模型。

对照沿用固定机位、原图像素尺寸和同一灯位。每张图依次为原图、上一版和本次灰泥与木框调整。

[第 1 层](output/skara-lime-timber-comparison-upper.png) · [G 层](output/skara-lime-timber-comparison-ground.png) · [新版 GLB](output/skara-lime-and-timber.glb) · [上一版 GLB](output/skara-floor-and-stairs.glb) · [上一版源码与素材](output/skara-floor-and-stairs-source.tar.gz)

### 家具构件细化

G 层书柜把顶板、立框和搁板前沿分开，柜与柜之间留缝。柜台保留原位置和高度，台面分三段拼板，接缝下设深色底衬，侧面有退进的围板和方腿。第 1 层书桌加强长向拼板缝、端围板和车木桌腿。床架拆成侧框与端框，床头增加弧形雕板，床柱改为较高的尖头车木柱。木件浅色磨损集中在棱边。

两层对照沿用固定机位、原尺寸和同一灯位。三栏依次为原图、上一版和本次家具调整。

[第 1 层](output/skara-furniture-comparison-upper.png) · [G 层](output/skara-furniture-comparison-ground.png) · [新版 GLB](output/skara-furniture-detail.glb) · [上一版源码与素材](output/skara-lime-and-timber-source.tar.gz)

### 台面小物件细化

G 层柜台的小箱采用旧黄铜，分出弧形箱盖、盖缝、包角和锁扣。水晶球改为浅银蓝色，配分层底座和夹爪。柜台上的三支法杖分别使用环形、菱形和十字杖头，配银蓝杖身和黄铜箍。第 1 层书桌上的书本增加分层书页、书脊和铜扣，卷轴有纸卷端面与靛蓝缎带，法杖分出黄铜镶座和切面宝石。

两层对照使用同一机位、原尺寸和同一灯位。三栏依次为原图、上一版和本次调整。

[台面原比例细节](output/skara-tabletop-close-comparison.png) · [第 1 层](output/skara-tabletop-comparison-upper.png) · [G 层](output/skara-tabletop-comparison-ground.png) · [新版 GLB](output/skara-tabletop-details.glb) · [上一版源码与素材](output/skara-furniture-detail-source.tar.gz)

### 地毯与被褥细化

G 层红毯改为暗红织底、暖红包边、赭金小花样与角部较长的流苏。第 1 层蓝毯改为深蓝织底、成组花结、双线包边及四边蓝灰流苏。床被使用灰蓝色暗花织面，两侧和床尾有下垂的褶皱，枕头与床裙改用冷象牙色亚麻。

两层对照沿用固定机位、原尺寸和同一灯位。三栏依次为原图、上一版和本次织物调整。

[织物原比例细节](output/skara-textile-close-comparison.png) · [第 1 层](output/skara-textile-comparison-upper.png) · [G 层](output/skara-textile-comparison-ground.png) · [新版 GLB](output/skara-textile-details.glb) · [上一版源码与素材](output/skara-tabletop-details-source.tar.gz)

### 三头烛台细化

两层三头烛台改用暖赭色黄铜台座、亮黄铜车纹及托盘外沿，支臂向外弯曲后上挑，并加入小卷饰。三支象牙色蜡烛高低略有不齐，有熔凹、蜡滴和烛芯。火焰采用弯曲尖头轮廓，暖黄色焰心过渡到橙色焰尖。烛台朝向略作旋转以呈现三支轮廓。复拍使用同一机位、原缩放、灯位和灯光强度。

[墙角、床边与书桌旁原比例细节](output/skara-candelabra-close-comparison.png) · [G 层](output/skara-candelabra-comparison-ground.png) · [第 1 层](output/skara-candelabra-comparison-upper.png) · [新版 GLB](output/skara-candelabra-details.glb) · [上一版源码与素材](output/skara-textile-details-source.tar.gz)

### 花盆、挂画、黑金箱与四屉柜

G 层花盆改为圆腹赭黄陶盆，叶片有尖梢和折脊。开花的盆栽增添竖直紫色花穗，挂画使用加宽的深木外框与细赭金内缘，并提高了挂画的位置。第 1 层黑金箱改为炭黑缎面钢与较宽圆弧金边，补上包角、底边和铆钉。四屉柜以窄弧形拉手、铜质固定点和暗色屉缝区分四层。

两层对照沿用相同机位、缩放和灯位。三栏依次为原图、上一版和本次细化。

[陈设原比例细节](output/skara-furnishing-close-comparison.png) · [G 层](output/skara-furnishing-comparison-ground.png) · [第 1 层](output/skara-furnishing-comparison-upper.png) · [新版 GLB](output/skara-furnishing-details.glb) · [上一版源码与素材](output/skara-candelabra-details-source.tar.gz)

### 水晶陈列架、门外招牌与火盆

G 层陈列架使用淡蓝透明钟形罩，带卷边和窄反光。细长青蓝晶体配金色小晶体、红色衬垫、绿漆立柱和方形镶金底座。门外招牌从墙面向外伸出，以带卷曲装饰和斜撑的蓝黑铁架悬挂深蓝饰金牌板。火盆分出厚口沿、弯曲铁脚、暗炭和橙黄炭面。按原图微调了陈列架、招牌和火盆位置。

两层截图沿用相同机位、缩放和灯位。三栏依次为原图、上一版和本次细化。

[陈列架、招牌与火盆原比例细节](output/skara-display-outdoor-close-comparison.png) · [G 层](output/skara-display-outdoor-comparison-ground.png) · [第 1 层](output/skara-display-outdoor-comparison-upper.png) · [新版 GLB](output/skara-display-sign-brazier.glb) · [上一版源码与素材](output/skara-furnishing-details-source.tar.gz)

### 独立墙体 tile 与 G 层入口

直墙、转角、拱窗与上层带木框的墙体各有独立的 tile 节点。相邻灰泥正面齐平，采用连续世界坐标的纹理。转角有填芯和交错的砂岩，灰泥底色及法线增加浅剥落。拱窗由两侧开孔墙面、侧壁和斜窗台组成，七个灰泥拱窗均通过双向射线验证。

入口木门使用不等宽门板、深色拼缝底板、收尖的锻铁铰链及凸起环形拉手。门边使用六道交错砂岩砖，室外石阶保留踏步尺寸，重点加深踏口的旧崩边。两层复拍沿用相同机位、比例和灯位。三栏依次为原图、上一版和本次细化。

[墙体与入口原比例细节](output/skara-wall-entrance-close-comparison.png) · [G 层](output/skara-wall-entrance-comparison-ground.png) · [第 1 层](output/skara-wall-entrance-comparison-upper.png) · [新版 GLB](output/skara-wall-entrance-details.glb) · [上一版源码与素材](output/skara-display-sign-brazier-source.tar.gz)

### Skara 房屋构件库

在本目录运行 `npm run preview`，打开 [构件库](http://127.0.0.1:4175/catalog.html)。先选楼层或类别，再选构件。选中单件后，预览和「导出当前 GLB」会以该件的挂点为原点，并内嵌使用的 PBR 贴图。选择「全部 / 重组整屋」可导出按清单恢复位置的整屋。

本地制作包在 `output/skara-modular-v1/`，包括 `house.glb`、`alternates.glb`、`manifest.json` 和 `checksums.json`。GLB 中每件的节点名是清单的 `id`。地图件还记录了 Graphic、坐标、Hue 和朝向。家具位置来自项目的室内布局记录。挂点使用米，Three.js 的 X、Y、Z 分别对应地图 X、高度、地图 Y。单件网格已包含建模时使用的尺寸及朝向，按清单的 `position` 平移即可复原。当前整屋的长地板逐板保留，屋面单元按所覆盖的地图格收纳瓦片。屋脊、山墙和檐口的连续结构作为独立拼装件。备用地图构件可单独导出，拼装时跳过 `placed: false` 的条目。

导出时先在「全部 / 重组整屋」保存 `house.glb`，然后在「备用地图构件」下保存 `alternates.glb`，再导出同一页面的 `manifest.json`。在本目录运行 `python3 validate-component-pack.py output/skara-modular-v1 --seal` 登记校验值。验证已有包时省略 `--seal`。此包用于 Three.js 制作预览，旧整屋 GLB 和客户端运行时资源继续使用各自的既有路径。

### 奇幻风格与 Hue

[奇幻构件库](http://127.0.0.1:4175/catalog.html)以样屋的暖色瓦片、深木料、浅灰泥与青蓝玻璃作为配色参考。屋瓦厚度、橡木木构、拱窗楔形石与石阶踏口使用新版几何，沿用现有的构件挂点和地图摆放。点击[查看保留版](http://127.0.0.1:4175/catalog.html?style=classic)可以打开此前的模型。

先选择 Hue 的材质类别，再选择颜色。底色图转换成保留亮度细节的染色底图，几何与法线、粗糙度和遮蔽贴图继续参与光照。选择「原材质」可恢复。使用自己的 `hues.mul` 时，在本机选取文件，输入十进制或十六进制 Hue 编号。3D 材质取该色阶的亮中调作为染色颜色，色表文件不上传。

「导出当前 GLB」会保存当前染色后的底色和 PBR 材质。奇幻原色制作包位于 `output/skara-fantasy-v1/`。导出或重新校验时，使用上一节的流程，把目录参数改为 `output/skara-fantasy-v1`。需打包原色版时，导出前先将染色范围选为「原材质」。
