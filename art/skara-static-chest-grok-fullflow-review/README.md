# 0x0E43 wooden chest

原版来自 `Client/Data Files/art.mul`。静态索引 `20035`，偏移 `19517214`，长度 `2720`。原始字节 SHA-256 为 `ef9c303bdd1338e3a5167298c9321a55fe314f269db3462e50abe016dbdbe5b2`，与目录记录一致。画布 50×62，不透明区域 (3, 1)–(39, 46)。

1. 物体是可放入物品的木箱，TileData 名称为 wooden chest，带 Container、Impassable，高度 4。组成部分是圆盖、箱身、黄铜包边和正面搭扣。
2. 盖在箱身之上，包边沿盖缘和箱角，搭扣贴在正面。箱盖闭合。
3. 箱身是深色木，包边和搭扣是黄铜。SkaraHD 清单里的材质类别已是 `wood`，面法线为 `(0, 1, 0)`，锚点 `(-3, -18)`。
4. `materials.json` 没有 graphic 3651。名称不会被推断成草地、水面或石面，所以没有追加条目。
5. v6 的提示词只写了轻微磨损和连续渐变，箱身 16×16 窗口的亮度起伏中位是 2.47。v8 写明沿盖的细粒磨损、受光处的浅划痕，以及由小刻面组成的锤打金边，见 `grok-v8-master.jpg` 与 `prompt-v8.txt`。母本约 32525 种颜色，暗部起伏中位 7.53，4×4 纯色块占比为 0。
6. 长轴约 58°，拉长 2.79 倍。金饰比 v6 更有厚度。正面又出现了一条搭扣带。
7. `0E43-v8.png` 为 200×248。均匀缩放 0.2346，一次预乘 Lanczos。透明度 235 级，半透明像素 2008。
8. 同目录的 normal、roughness、faces、ao 与 v8 底色同一网格。箱身粗糙度中位 208，黄铜中位 119。可见面为 85。

对照图是 `comparison-v8.png`。运行时 SkaraHD 目录里的 0E43 贴图尚未替换。

v9 在 v8 的箱身、相机和锤打金饰上补了两处：侧面一只闭合的黄铜拉环，箱盖上两条横过圆顶的金属条板。母本是 `grok-v9-master.jpg`，提示词是 `prompt-v9.txt`。`0E43-v9.png` 为 200×248，均匀缩放 0.2337，一次预乘 Lanczos。透明度 230 级，半透明像素 2016，黄铜像素 3061。同目录的 normal、roughness、faces、ao 已改按 v9 底色重算。箱身粗糙度中位 208，黄铜中位 119。对照图是 `comparison-v9.png`。运行时贴图仍未替换。

v10 按原图重定两处位置。拉环挂在箱身右下的短端面，不在长正面。箱盖由一排横向锤打黄铜条板拼成，条板之间是深色接缝。母本是 `grok-v10-master.jpg`，提示词是 `prompt-v10.txt`。`0E43-v10.png` 为 200×248，均匀缩放 0.2329，一次预乘 Lanczos。透明度 232 级，半透明像素 2014，黄铜像素 5388。normal、roughness、faces、ao 已按 v10 底色重算。箱身粗糙度中位 208，黄铜中位 119。对照图是 `comparison-v10.png`。运行时贴图仍未替换。

v12 改用箱子自身坐标。前是带搭扣的长侧面，左右轴连接两侧金拱。箱盖由五块与箱身相同的深色粒面条板组成，接缝从一侧金拱连到另一侧，沿前后叠放。黄铜只留在两端拱、包角、正面搭扣和右下短端面的拉环。母本是 `grok-v12-master.jpg`，提示词是 `prompt-v12.txt`。`0E43-v12.png` 为 200×248，均匀缩放 0.2335，一次预乘 Lanczos。透明度 234 级，半透明像素 2012，黄铜像素 1414。normal、roughness、faces、ao 已按 v12 底色重算。箱身粗糙度中位 208，黄铜中位 119。对照图是 `comparison-v12.png`。

v12 已通过评审并登记。源图在 `tools/skara-sources/statics/0E43.png`，附带同名 normal、roughness、ao、faces。`tools/skara-hd.py` 的 `authored_statics` 把 `0x0E43` 记为 `wood`。运行时 `SkaraHD/0E43-albedo.png` 与四张辅助图已换成这一组。清单条目仍是宽 50、高 62、倍率 4、锚点 `[-3, -18]`、面法线 `(0, 1, 0)`。`materials.json` 没有追加 graphic 3651。替换前的运行时五张图在 `Data/WorldMaterials/SkaraHD_backup_0E43_v4_20261126_114401`。
