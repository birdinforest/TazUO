# Skara 木瓦屋 · Three.js 构件原型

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

[整屋对照](output/map-compare.png) · [移除屋顶对照](output/map-cutaway.png) · [地图实例与 Graphic 映射](assets/map-building/building.json)

- 选区为 TazUO 开发配置所用的 Lodor 地图 0，X 6906–6923、Y 224–234。由 `staidx0.mul` 和 `statics0.mul` 按矩形读取建筑结构白名单，得到 35 种 Graphic、752 条实例。其中有 170 条坡瓦或脊瓦、280 条地板和 156 条石基记录。数据保留各条实例的 X、Y、Z、Hue 和文件偏移，图形高度来自 `tiledata.mul`。
- 左侧的 Three.js 精灵层从原始 `art.mul` 解码；染色取 `hues.mul` 色表，绘制锚点和深度参考 TazUO 的静态绘制路径。画面用于离线结构对照，场景只包含选中建筑的结构图形。
- 右侧逐条选择 3D 构件。地图记录没有单独的旋转字段，墙轴、斜撑、角件、屋坡和石阶朝向由 Graphic 规则确定。屋坡从相邻记录每格 3 Z 的高度差建立。墙厚、檐口、瓦片厚度和柱脚偏移为几何拟合量。
- 3D 正交相机校准到地图投影 `((X−Y)×22, (X+Y)×22−Z×4)`。实例原点的投影逐条核对。两侧材质和光照独立，3D 侧的石阶染色为近似，室内陈设、地形、动态物件和场景光照未纳入这次对照。

重新提取时，将本机 TazUO 配置中的 `ultimaonlinedirectory` 传给脚本。提取以只读方式打开原资源，输出文件自带输入文件的 SHA-256：

```sh
python extract-map-building.py --data "/path/to/Client/Data Files"
```
