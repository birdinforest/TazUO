# 0x0A0C wall torch

原版来自资源目录 `png/static-0A0C.png`。画布 44×44，不透明区域 (16, 1)–(32, 32)。TileData 名称是 wall torch，带 Transparent、LightSource、Animation，高度 15。`animdata` 有 5 帧，偏移为 1、2、1、2、0，另外两张是 `0x0A0D` 和 `0x0A0E`。这一轮只画 `0x0A0C`。

1. 物体是钉在墙上的火把。组成部分是右侧竖铁条、短铁臂、小铁环、一根木杆和杆头的火苗。
2. 墙是后。竖铁条贴墙。木杆的燃烧端朝向前方，在画面左上；杆尾从铁环下方露出，伸向右下。
3. 铁条、铁臂和铁环是锤打过的深色铁。木杆是顺杆的木纹。火苗中心偏黄，外缘偏橙。SkaraHD 清单里的材质类别已是 `detail`，面法线为 `(1, 0, 0)`，锚点 `(0, 0)`。
4. `materials.json` 没有 graphic 2572。名称不会被推断成草地、水面或石面，所以没有追加条目。

v1 和 v2 把木杆画成了粗木头，火苗和墙板也偏大。v3 收成细杆、短杆尾、窄铁条和小火苗，见 `grok-v3-master.jpg` 与 `prompt-v3.txt`。

`0A0C-v3.png` 为 176×176。火把放进原版不透明区域的 4 倍框里，一次预乘 Lanczos。透明度 208 级，半透明像素 1755。同目录的 normal、roughness、faces、ao 与这张底色同一网格。木纹粗糙度中位 207，铁中位 123，火焰中位 168。可见面为 85。

对照图是 `comparison-v3.png`。

v3 已通过评审并登记。源图在 `tools/skara-sources/statics/0A0C.png`，附带同名 normal、roughness、ao、faces。`tools/skara-hd.py` 的 `authored_statics` 把 `0x0A0C` 记为 `detail`。运行时 `SkaraHD/0A0C-albedo.png` 与四张辅助图已换成这一组。清单条目仍是宽 44、高 44、倍率 4、锚点 `[0, 0]`、面法线 `(1, 0, 0)`、`animationBase` 2572。`materials.json` 没有追加 graphic 2572。替换前的运行时五张图在 `Data/WorldMaterials/SkaraHD_backup_0A0C_v1_20261126_131212`。`0x0A0D` 和 `0x0A0E` 仍是原来的帧。
